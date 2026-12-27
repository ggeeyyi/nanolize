#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A look at the motion before it is fixed (config `motion_look`, off by default).

In a scene led by data the motion of what it shows is chosen once, at the end of stage 2 (Sim.keep), and from then
on no session may move a bound thing. The first time anybody sees that motion at the size of the film is the
review of the locked shots in stage 4: what the review misses in the motion then can only be worked around. This
module shows the motion earlier, twice, while it can still be changed, to the seats that will later review the
shots and to a program:

  station `plan`   after the lead's hand-over and its previs (stage 1): the lead's blockout with the lead's first
                   data through every led shot's camera. Open here: the plan (framing, lens, where the camera
                   stands, the frame of an event), the sizes the data and the set share, and the data itself.
  station `data`   in Sim.decide(), after the scheduler's own runs of the candidates and before Sim.keep fixes
                   the data: the same blockout with the simulation that is about to be taken. Open here: the
                   simulation (an amplitude, a speed, a timing, the ride of a camera on a channel).

What is shown (kit/motionsee.py, one code task per led shot, in the same Blender as kit/motiondraft.py): the strip
(every frame of a shot of at most 32 frames, four runs of eight neighbours of a longer one, and below them a line
of pixels and the traces of the values that change: the card says which, from the view's own record,
strip_shows()), bursts cut out of the frame at the size the audience gets (on as many sheets as keep every picture
inside what the judge path hands to a seat as it is: both families of seats get the same files), and the numbers of a program that
followed every thing the data moves through the camera at every frame, in pixels of the delivered frame, with the
events of the plan and of the data by frame. Who looks: the checklist seats of the shot review (one of each family
that takes part), with the review's own questions about motion (judge/MOTIONLOOK.md), and the program, which
states what the contract's own numbers decide (a target smaller than its `min_px`, a target of which nothing is
inside the frame at any frame of its window).

Config keys (all absent by default; with them absent no function here starts a task, asks a seat or writes a file):

  motion_look          "off" | "report" | "act".
                       report: every finding is on record (RUN/motionlook/<station>/record.json), is an item of the
                         ledger where the run keeps one (source `look`, born with its `reach`, `reach_by` this
                         look, how a cure is shown (`verify_by`: the program's numbers made again), its question,
                         who raised it, at which station and what it rests on), and is the station's report
                         (RUN/motionlook/<station>/REPORT.md). Nothing of the lane changes.
                       act: as report, and a finding whose cure is still open at the station becomes an order.
                         Station data: one more simulation session (roles/SIM.md with roles/SIM_LOOK.md) revises the
                         program that was about to be taken; its version goes through the SAME admission (the
                         scheduler's two runs, Sim.verdict), is looked at again with the same rows of bursts, and
                         replaces the candidate only when the look finds an order cured and nothing worse (the
                         closing standard below). Otherwise the candidate stays as it was.
                         Station plan: one more session of the lead revises its own plan (roles/LEAD.md with
                         roles/LEAD_LOOK.md); the revision goes through the same hand-over check and previs, is
                         looked at again, and replaces the plan on the same terms.
  motion_look_at       ["data"] (default) | ["plan"] | ["plan", "data"]
  motion_look_rounds   1 (default): revisions per station at most; 0: none (act then orders nothing)
  motion_look_min      10 (default): minutes of one revision session

Switches below the key (each false by default; with all of them absent a view is the look as it was, byte for byte:
the same files to the view task, the same pictures, the same record, the same question). Each is the look's own:
kit/motiondraft.py and its strip, which lanework/motionrank.py shows too, are not changed by any of them.

  motion_look_windows  true: a window for every event the contract places. The strip pictures four runs of eight
                       frames; an event whose own window (the frame - 4 to + 3) is not whole in them gets it whole
                       in further pictures of the draft's frames (<shot>_windows<i>.png), in rows of eight in order,
                       as many rows to a picture as stay inside what a seat gets as it is. Windows that meet are one
                       run: a frame is pictured once there, so these pictures hold at most the shot's own frames.
  motion_look_rows     true: a row of the bursts, at the size of the film and with the shot's own shutter, for every
                       event the contract places that no row shows so: cut around the thing whose own motion changes
                       most at the event, the frame - 3 to + 4. Rows that meet are one run, a row every eight frames:
                       at most the shot's own frames once. What a window of the draft cannot show and such a row can:
                       a thing or a step smaller than the draft's pixel (a frame 960 wide is drawn 240 wide: four
                       pixels of the film are one), a contact, the blur of the shot's shutter at the film's size.
  motion_look_traces   true: the seats get the look's own strip (the strip's pictures and line of pixels as they
                       are, its traces drawn again) with a least size for a change: a trace is coloured only where
                       its value is further than the kit's own "the same value" (kit/channels.py allowance(): a
                       millionth and four steps of single precision) from where it last counted a change, so what
                       has added up counts and a slow creep is not lost; a value nothing of the file is keyed from
                       (kind `free`) by four steps of double precision, so only rounding is taken out; a trace with
                       no counted change is drawn level with its range beside it. Every value stays in
                       timeline.json and every number of the question's table is as it was. Limits: a scene built
                       at a scale where a micrometre is a motion is drawn level (the lock's own proof is as coarse
                       there); a creep slower than the line in half a second is drawn as single steps, not one rise.
  motion_look_frames   true: every frame of the shot once, in further pictures of the draft's frames
                       (<shot>_frames<i>.png), eight to a row in order, as many rows to a picture as stay inside
                       what a seat gets as it is. It rests on no list of events, the contract's or the data's: it
                       is coverage (no frame of the shot is unseen), not detail: a frame is as wide there as in
                       the strip (240 px), whatever the size of the film, and the card says both widths. With
                       motion_look_windows the windows need no pictures of their own (every window is whole in
                       these) and the number of a frame at which the contract places an event is in colour there.
  motion_look_data_events  true, with motion_look_windows or motion_look_rows (alone it is refused): what those two
                       read is every event the contract places AND every event of the data, all of them, whether
                       the question's table lists them or not (the table stays as it is, at most 80 events). One
                       rule places and joins both sources: a window around each, a row at the size of the film for
                       each that no row shows so, and windows or rows that meet are one run. So the most a shot can
                       cost is its own frames once in the draft's pictures and once at the size of the film. The
                       number of a frame at which only the data holds an event is blue; the card says both sources.

The closing standard is the ledger's, not this module's (checks/closing.py where the tree has it; the same rule is
written out below for a tree without): a finding is cured only when every seat that was asked answered and says
cured, at least two seats were asked, none of them made the change, and, where the finding names a thing the
program measures, the thing's numbers are not the ones of before; one seat's "cured" on unchanged numbers cures
nothing. "worse" from any seat, or anything else of the motion found worse, loses the whole revision. What is
not cured stays open with its reason (`open_reason`: still | worse | unverified | upstream_not_offered | bounds).
That verdict decides one thing: which version of the motion goes on. It closes no item: before the lock there is no
picture that will be delivered, and the ledger closes a finding by a look at such a picture. A finding that a kept
revision cured stays open with the record of the cure (`cure`, in the form of the ledger's closing record,
`asked_of.version` the revision) and the program's numbers of before and after as its `fact`; like every open item
of its shot it is put to the triage seat on the locked shot (closure.triage_begin), and that look settles it.

An answer belongs to the version it was asked of. The ledger hears of a cure when the look ends, and only of a cure
that was asked of the version that goes on; with more than one round, a cure asked of an earlier revision that a
later one replaced is not carried: its item stands open and says so. A revision moves every shot its data or plan
leads: every led shot whose pictures are not those of before is put to the same seats, with an order or without;
"something else got worse" from any of them loses the revision, and a changed shot that was not judged (a seat
left no answer, or could not tell: no verdict is never a pass) is an open item of the ledger of its own
(`<station>_changed<round>`) when the revision is kept.

The look never blocks a scene: a view that fails, a seat that does not answer or a record that cannot be written
is logged and the lane goes on as it would have without the look. A failure inside the look, at any point, ends it
without a verdict, and unverified means reverted: what stood before the look began is what goes on (hand/ is put
back byte for byte, the note of the stage, the candidates and their runs are as they were), no cure of this look is
in the ledger, every item of it is open and says how the look ended, and so does the record. Only a plan that
cannot be put back stops the scene. A changed question (lib.QuestionChanged) and a refusal reach the scheduler as
from every other step.
"""
import copy
import hashlib
import json
import shutil
import time
from pathlib import Path

import ask
import closure
import evidence
import lib

MODES = ('off', 'report', 'act')
STATIONS = ('plan', 'data')
REACH = dict(data='data', plan='plan', set='set', later='shot')      # a seat's word for who can cure it -> the item's `reach`
OPEN_AT = dict(plan=('plan', 'set'), data=('data',))                   # which reach a station can still order
QUESTIONS = ('subject_found_at_once', 'framing_balanced', 'something_moves', 'motion_reads', 'events_show', 'camera_serves')
FOLDER = 'motionlook'
# why a finding stays open after a revision (the classes of checks/closing.py): "cured" is only met here when the
# revision as a whole was not kept: the change made for it made something else worse
LEFT = {'worse': 'worse', 'still there': 'still', 'cured': 'worse'}
SOURCE = 'look'
TRACES = 16                # kit/motiondraft.py sheet(): so many of the values of the data that change have a trace on the strip (a test holds the two equal)
TRACE_MARGIN = 464         # kit/motiondraft.py sheet(): a trace has so many columns fewer than the strip is wide (a test holds the two equal)
# Keys of mechanisms that change a plan, the data or the ledger after this look (they are in the tree after a join),
# with their values for "off": `act` beside one of them is refused until a joint test of the two exists.
UNTESTED_BESIDE = dict(reopen_rounds=(0, None, False), closure_label=('off', None, False), closure_verify=('off', None, False),
                       deps=(False, None, 'off', 0))
CMD = ('cd ~/work && blender -b --factory-startup -t 8 --python-exit-code 1 -P out/build.py -P ~/kit/motiondraft.py '
       '-P ~/kit/motionsee.py -- --shot %s > out/look.log 2>&1')
OPEN_TEXT = dict(
    plan='nothing is built on this plan yet. The framing, the lens, the place of the camera, the frames of the events, the sizes '
         'of the bodies and the motion itself are all still open; the motion you see is the lead\'s first, plain version, which a '
         'simulation will replace.',
    data='the simulation you see is about to be taken for the whole scene and can be revised once more (an amplitude, a speed, a '
         'timing, the ride of a camera on a channel). The plan and the set are built on already: what only they can cure goes on '
         'record for their owners.')


# ---------------------------------------------------------------- the keys
def mode(cfg):
    return (cfg or {}).get('motion_look', 'off')


def on(cfg, station=None):
    """Is the look on (at this station)? False for every config without the key."""
    return mode(cfg) in ('report', 'act') and (station is None or station in (cfg.get('motion_look_at') or ['data']))


def rounds(cfg):
    return int(cfg.get('motion_look_rounds', 1)) if mode(cfg) == 'act' else 0


def minutes(cfg):
    return float(cfg.get('motion_look_min', 10))


def more(cfg):
    """What a view makes beyond the look as it was (the switches below the key): {name: True} of those that are on."""
    asked = dict(windows=cfg.get('motion_look_windows', False), rows=cfg.get('motion_look_rows', False), traces=cfg.get('motion_look_traces', False),
                 frames=cfg.get('motion_look_frames', False), data=cfg.get('motion_look_data_events', False))
    return {name: True for name, v in asked.items() if v is True}


def validate(cfg):
    """A wrong value stops the scene at its start, with a sentence. Nothing for a config without the keys."""
    for key in ('motion_look_windows', 'motion_look_rows', 'motion_look_traces', 'motion_look_frames', 'motion_look_data_events'):
        if type(cfg.get(key, False)) is not bool:
            raise ValueError('config: "%s" is true or false; got %r' % (key, cfg.get(key)))
    if cfg.get('motion_look_data_events') and not (cfg.get('motion_look_windows') or cfg.get('motion_look_rows')):
        raise ValueError('config: "motion_look_data_events" widens what "motion_look_windows" and "motion_look_rows" read: it needs one of them')
    m = cfg.get('motion_look', 'off')
    if m not in MODES:
        raise ValueError('config: "motion_look" is off, report or act; got %r' % (m,))
    at = cfg.get('motion_look_at', ['data'])
    if not isinstance(at, list) or not at or len(set(map(str, at))) != len(at) or any(s not in STATIONS for s in at):
        raise ValueError('config: "motion_look_at" is a list of plan, data; got %r' % (at,))
    r, mins = cfg.get('motion_look_rounds', 1), cfg.get('motion_look_min', 10)
    if type(r) is not int or not 0 <= r <= 3:
        raise ValueError('config: "motion_look_rounds" is 0 to 3 revisions per station; got %r' % (r,))
    if isinstance(mins, bool) or not isinstance(mins, (int, float)) or not 0 < mins <= 240:
        raise ValueError('config: "motion_look_min" is the minutes of one revision session, above 0; got %r' % (mins,))
    if m == 'off':
        return
    if not cfg.get('data'):
        raise ValueError('config: "motion_look" looks at motion that comes from data: it needs "data": true')
    if cfg.get('mode') == 'solo':
        raise ValueError('config: "motion_look" needs a team: a scene of one session has no stage in which its motion is still open')
    if m == 'act' and cfg.get('motion_review'):
        raise ValueError('config: "motion_look": "act" beside "motion_review" is not built: the rank fixes its winner '
                         '(motionrank.verify). Use "motion_look": "report" with it')
    beside = [key for key, off in UNTESTED_BESIDE.items() if cfg.get(key, off[0]) not in off]
    if m == 'act' and beside:
        raise ValueError('config: "motion_look": "act" beside %s is refused: no test holds what a revision of the look and that '
                         'mechanism do to the same scene. Use "motion_look": "report" with it' % ', '.join('"%s"' % key for key in beside))


# ---------------------------------------------------------------- one look of one version of the motion
def led(con):
    return {s['id']: s for s in con['shots'] if s.get('data')}


def inspect(out, shot, pin, asked=None):
    """What a view task left is the look of this shot and of this version of the data, whole. asked: what the view
    was to make beyond the look as it was (more()): a view that made less, or more, is no view."""
    t, k = lib.read_json(out / 'check/timeline.json'), lib.read_json(out / 'check/look.json')
    evidence.require(all(x['shot'] == shot['id'] and x['frames'] == shot['frames'] and x['pin'] == pin for x in (t, k)), 'wrong motion look')
    evidence.require(isinstance(k.get('things'), list) and isinstance(k.get('camera'), dict) and isinstance(k.get('events'), list), 'incomplete look')
    shown(out / 'check/motion.png', t['size'])
    sheets, rows = k.get('sheets'), [b.get('row') for b in k.get('bursts') or []]
    evidence.require(isinstance(sheets, list) and all(isinstance(s, dict) and s.get('file') == 'look%d.png' % i and s.get('rows') for i, s in enumerate(sheets, 1)),
                     'incomplete look: the sheets of the bursts')
    evidence.require(len(set(rows)) == len(rows) and [x for s in sheets for x in s['rows']] == rows
                     and all(b.get('sheet') == i for i, s in enumerate(sheets, 1) for b in k['bursts'] if b['row'] in s['rows']),
                     'the sheets of the bursts do not hold every row once, in order')
    for s in sheets:
        shown(out / 'check' / s['file'], s['size'])
    evidence.require((k.get('more') or {}) == (asked or {}) and all((name in k) == bool((asked or {}).get(key))
                     for key, name in (('windows', 'windows'), ('rows', 'rows_for_events'), ('traces', 'strip'), ('frames', 'every_frame'))),
                     'the look is not the one that was asked for: asked %s, made %s' % (json.dumps(asked or {}, sort_keys=True), json.dumps(k.get('more') or {}, sort_keys=True)))
    if k.get('windows'):
        w = k['windows']
        frames = w.get('frames')
        evidence.require(isinstance(w.get('sheets'), list) and all(isinstance(s, dict) and s.get('file') == 'windows%d.png' % i and s.get('rows')
                                                                   for i, s in enumerate(w['sheets'], 1))
                         and isinstance(frames, list) and all(type(f) is int and 1 <= f <= k['frames'] for f in frames) and frames == sorted(set(frames))
                         and [f for s in w['sheets'] for r in s['rows'] for f in r] == frames,
                         'the pictures of the windows do not hold every frame of the windows once, in order')
        for s in w['sheets']:
            shown(out / 'check' / s['file'], s['size'])
        evidence.require(('data' in w) == bool((asked or {}).get('data'))
                         and ('data' not in w or (isinstance(w['data'], list) and all(type(f) is int and 1 <= f <= k['frames'] for f in w['data']) and w['data'] == sorted(set(w['data'])))),
                         'the windows do not say the frames of the data\'s events as they were asked to')
    if k.get('rows_for_events'):
        evidence.require(all(isinstance(x, dict) and x.get('source') in (('plan', 'data') if (asked or {}).get('data') else ('plan',)) for x in k['rows_for_events'].get('events') or []),
                         'the rows for events read other events than they were asked to')
    if k.get('every_frame'):
        w = k['every_frame']
        evidence.require(isinstance(w.get('sheets'), list) and w['sheets'] and all(isinstance(s, dict) and s.get('file') == 'frames%d.png' % i and s.get('rows')
                                                                                   for i, s in enumerate(w['sheets'], 1))
                         and [f for s in w['sheets'] for r in s['rows'] for f in r] == list(range(1, k['frames'] + 1)),
                         'the pictures of every frame do not hold every frame of the shot once, in order')
        evidence.require(('data' in w) == bool((asked or {}).get('data') and (asked or {}).get('windows')) and ('data' not in w or w['data'] == (k.get('windows') or {}).get('data')),
                         'the pictures of every frame do not say the frames of the data\'s events as the windows do')
        for s in w['sheets']:
            shown(out / 'check' / s['file'], s['size'])
    if k.get('strip'):
        evidence.require(k['strip'].get('file') == 'look_strip.png' and k['strip'].get('size') == t['size'], 'the look\'s own strip is not of the size of the strip')
        shown(out / 'check' / k['strip']['file'], k['strip']['size'])
    return k


def shown(path, size):
    """A picture of the look is whole and is one that every seat gets as it is. Over either limit the judge path
    (common/ask.py) hands a Claude seat a scaled copy and a Codex seat the file: a cut of one pixel for one pixel
    would be true for one family only, so such a view is no view."""
    evidence.picture(path, size)
    evidence.require(max(size) <= ask.MAX_PX and path.stat().st_size <= ask.MAX_BYTES,
                     '%s is over what a seat gets as it is (%d px, %d bytes): %d x %d px, %d bytes'
                     % (path.name, ask.MAX_PX, ask.MAX_BYTES, size[0], size[1], path.stat().st_size))




def _n(v, digits=1):
    return '-' if v is None else '%.*f' % (digits, v)


def line_of(t, size):
    """One thing of a look as one line of words and numbers."""
    w, o = t.get('whole') or {}, t.get('own') or {}
    if t['kind'] == 'carrier':
        return None
    if not t.get('found'):
        return '%s %s: not in the blockout%s%s' % (t['kind'], t['name'], '; window %d to %d' % tuple(t['window']) if t.get('window') else '',
                                                   '; the contract asks at least %s px of a 3840 frame' % t['min_px'] if t.get('min_px') else '')
    said = ['%s %s:' % (t['kind'], t['name'])]
    if t.get('by') == 'box' and w.get('width') is not None:
        said.append('%s x %s px in the frame (%s %% of its width)' % (_n(w['width'], 0), _n(w['height'], 0), _n(100 * w['width'] / size[0])))
        if t.get('min_px'):
            said.append('its box is %d px of a 3840 frame, the contract asks at least %s' % (w.get('box_uhd') or 0, t['min_px']))
    else:
        said.append('followed by its own place (it has no box in this frame)')
    if t.get('inside') is not None and t['inside'] < 1:
        said.append('%s %% of it is inside the frame over the shot (%s %% at most)%s' % (
            _n(100 * t['inside'], 0), _n(100 * t['inside_most'], 0),
            ', some of it from frame %d to %d' % (t['first_in'], t['last_in']) if t.get('first_in') else ', none of it at any frame'))
    cut = {k: v for k, v in (t.get('cut_by') or {}).items() if v}
    if cut:
        said.append('cut by the ' + ', '.join('%s edge in %s %%' % (k, _n(100 * v, 0)) for k, v in sorted(cut.items())) + ' of the frames')
    said.append('own motion%s: step %s px rms, largest %s, travel %s px' % (
        ' against %s' % t['against'] if t.get('against') else '', _n(o.get('step_rms'), 2), _n(o.get('step_max'), 2), _n(o.get('travel'))))
    said.append('in the picture: step %s px rms, travel %s px' % (_n(w.get('step_rms'), 2), _n(w.get('travel'))))
    if w.get('surface_travel') is not None:
        said.append('its surface about its middle: %s px a frame rms, %s px in all' % (_n(w.get('surface_rms'), 2), _n(w.get('surface_travel'))))
    if t.get('window') and t.get('own_in_window'):
        i = t['own_in_window']
        said.append('in its window %d to %d: own travel %s px, largest step %s, %s %% of it inside the frame' % (
            t['window'][0], t['window'][1], _n(i.get('travel')), _n(i.get('step_max'), 2), _n(100 * ((t.get('edges_in_window') or {}).get('inside') or 0), 0)))
    return '; '.join(said)


def table(k):
    """The numbers of one look as the text a seat reads."""
    W, H = k['size']
    c = k['camera']
    out = ['The frame is %d x %d px, %d frames at %g fps.' % (W, H, k['frames'], k['fps'])]
    for key, what in (('far', 'a point far away on its axis (its turning alone)'), ('near', 'a point as far away as the things are (its turning and its travel)')):
        m = c.get(key) or {}
        if m.get('seen'):
            out.append('camera, %s: step %s px rms, largest %s, travel %s px' % (what, _n(m.get('step_rms'), 3), _n(m.get('step_max'), 2), _n(m.get('travel'))))
    if c.get('rides'):
        out.append('The camera rides %s, which the data moves.' % ', '.join(c['rides']))
    out += [x for x in (line_of(t, (W, H)) for t in k['things']) if x]
    mv, q = k.get('moving') or {}, k.get('quiet') or {}
    if mv:
        out.append('The outlines of the %d thing(s) that the data moves by a pixel or more cover %s %% of the frame in this blockout (the card of '
                   'motion aims for 10 %% or more in the finished shot, where the packages and the media add to it).' % (mv['things'], _n(100 * mv['share'])))
    if q:
        out.append('Stretches of %d frames or more in which nothing the data moves stirs %s px a frame or more in this frame: %s.'
                   % (q['run'], q['least'], ', '.join('%d to %d' % tuple(x) for x in q['spans']) or 'none'))
    if k.get('unbound'):
        out.append('Channels that move nothing in these pictures: ' + ', '.join(u['channel'] for u in k['unbound']) + '.')
    out.append('Events (frame, who says so, kind; then the things whose own motion changes most there: the change of their step in px a frame / '
               'their travel in px over five frames / the largest step of their surface about their middle, px a frame; then the first two '
               'for the camera):')
    for e in k['events']:
        out.append('  %d %s %s%s%s: %s; camera %s' % (
            e['frame'], e['source'], e.get('kind'), ' "%s"' % e['what'] if e.get('what') else '', ' shows %s' % json.dumps(e['shows']) if e.get('shows') else '',
            ', '.join('%s %s/%s/%s' % (m['thing'], _n(m['turn'], 2), _n(m['travel']), _n(m.get('spin'), 2)) for m in e.get('moves') or []) or 'nothing listed',
            '%s/%s' % (_n((e.get('camera') or {}).get('turn'), 2), _n((e.get('camera') or {}).get('travel'), 2))))
    if k.get('events_not_listed'):
        out.append('  not listed: ' + ', '.join('%d %s' % (n, kind) for kind, n in sorted(k['events_not_listed'].items())))
    for ph in k.get('phases') or []:
        out.append('Phase "%s" of process %d of the plan (frames %d to %d, the part of the frame from (%d, %d) to (%d, %d)%s): %s.' % (
            ph['phase'], ph['process'], ph['frames'][0], ph['frames'][1], *ph['box'], '; row %s of the bursts' % ph['row'] if ph.get('row') else '',
            '; '.join('%s own travel %s px, largest step %s, its surface at most %s px a frame' % (m['thing'], _n(m.get('travel')), _n(m.get('step_max'), 2),
                                                                                                _n(m.get('spin_max'), 2)) for m in ph.get('things') or [])
            or 'nothing the data moves touches it'))
    for b in k.get('bursts') or []:
        out.append('Row %s of the bursts (in %s): %s, frames %d to %d, the part of the frame from (%d, %d) to (%d, %d)%s%s.' % (
            b['row'], sheet_names(k, k['shot'])[b['sheet'] - 1], b['thing'], b['frames'][0], b['frames'][1], *b['cut'],
            '' if not b.get('larger') else ', the middle of its box' if b.get('kind') == 'phase' else ', which it leaves',
            '' if b.get('kind') != 'event' else '; a row for %s' % row_events(k, b) if b.get('events')
            else '; the frames after the events of the row before it'))
    out += unshown(k)
    out += ['Note: ' + x for x in k.get('notes') or []]
    return '\n'.join(out)


def said_events(frames):
    return 'event%s at frame%s %s' % (('', '', frames[0]) if len(frames) == 1 else ('s', 's', spoken([str(f) for f in frames])))


def with_data(k):
    """Does this look read the data's events beside the contract's (config `motion_look_data_events`)?"""
    return bool((k.get('more') or {}).get('data'))


def placed(k):
    """Whose events the windows and the rows for events of a look read, as words that go on "event"."""
    return 'the contract places or the data holds' if with_data(k) else 'the contract places'


def inked(k):
    """Which numbers are in colour in the pictures of windows and of every frame of a look, as a clause."""
    return 'The number of a frame at which the contract places an event is orange' + (', that of a frame at which only the data holds one is blue' if with_data(k) else '')


def said_both(plan, data):
    """Events of both sources as words: "the contract's events at frames 12 and 30 and the data's events at frames 13 to 15 and 40" (the data's as runs:
    there can be many)."""
    return ' and '.join((['the contract\'s %s' % said_events(plan)] if plan else [])
                        + (['the data\'s event%s at frame%s %s' % (('', '', data[0]) if len(data) == 1 else ('s', 's', runs_of(data)))] if data else []))


def row_events(k, b):
    """The events a row for events is for, as words of its line of the table."""
    if not with_data(k):
        return 'the contract\'s %s' % said_events(b['events'])
    plan = {x['frame'] for x in k['rows_for_events']['events'] if x.get('source') == 'plan'}
    data = {x['frame'] for x in k['rows_for_events']['events'] if x.get('source') == 'data'}
    return said_both([f for f in b['events'] if f in plan], [f for f in b['events'] if f in data])


def unshown(k):
    """With the rows for events (config `motion_look_rows`): which events the contract places are in which row at the
    size of the film, and which are in none, as lines of the table. Nothing for a look without them. With the data's
    events too (`motion_look_data_events`) the lines say both sources, the data's by runs of frames."""
    e = (k.get('rows_for_events') or {}).get('events')
    if e is None:
        return []
    if with_data(k):
        by_row, none = {}, {}
        why = lambda x: ('the thing whose motion changes most there, %s, is outside the cut of row %s' % (x['thing'], x['outside']) if x.get('outside')      # noqa: E731
                         else 'nothing the data moves changes its motion there inside the frame' if not x.get('thing') else 'no row shows %s there' % x['thing'])
        for x in e:
            if x.get('row') or x.get('at'):
                by_row.setdefault(x.get('row') or x['at'], ([], []))[x['source'] == 'data'].append(x['frame'])
            else:
                none.setdefault((x['source'], why(x)), []).append(x['frame'])
        out = ['The events the contract places and the events the data holds, at the size of the film: '
               + ('; '.join('row %s shows %s' % (row, said_both(*by_row[row])) for row in sorted(by_row, key=lambda r: (len(r), r))) or 'no row shows one') + '.']
        if none:
            out.append('Events that no row shows at the size of the film: ' + '; '.join(
                '%s (%s)' % (said_both(frames if source == 'plan' else [], frames if source == 'data' else []), reason) for (source, reason), frames in none.items()) + '.')
        return out
    by_row, none = {}, []
    for x in e:
        if x.get('row') or x.get('at'):
            by_row.setdefault(x.get('row') or x['at'], []).append(x['frame'])
        else:
            none.append('%d (%s)' % (x['frame'], 'the thing whose motion changes most there, %s, is outside the cut of row %s' % (x['thing'], x['outside']) if x.get('outside')
                                     else 'nothing the data moves changes its motion there inside the frame' if not x.get('thing') else 'no row shows %s there' % x['thing']))
    out = ['The events the contract places, at the size of the film: ' + ('; '.join('row %s shows the %s' % (row, said_events(by_row[row])) for row in sorted(by_row, key=lambda r: (len(r), r)))
                                                                         or 'no row shows one') + '.']
    if none:
        out.append('Events the contract places that no row shows at the size of the film: frame ' + '; frame '.join(none) + '.')
    return out


def seat_models(cfg, panel=1):
    """The families of the checklist seats (sched.check_seats). panel 2: at least two seats, for a verdict."""
    models = ['codex'] + (['claude'] if cfg.get('fable') else [])
    return models if panel < 2 or len(models) > 1 else models * 2


def sheet_names(k, sid, pre=''):
    """The names under which a seat or a session gets the sheets of the bursts, in their order."""
    return ['%s%s_bursts%d.png' % (pre, sid, i) for i, _ in enumerate(k.get('sheets') or [], 1)]


def window_names(k, sid, pre=''):
    """The names under which a seat or a session gets the pictures of the windows (config `motion_look_windows`)."""
    return ['%s%s_windows%d.png' % (pre, sid, i) for i, _ in enumerate((k.get('windows') or {}).get('sheets') or [], 1)]


def frame_names(k, sid, pre=''):
    """The names under which a seat or a session gets the pictures of every frame (config `motion_look_frames`)."""
    return ['%s%s_frames%d.png' % (pre, sid, i) for i, _ in enumerate((k.get('every_frame') or {}).get('sheets') or [], 1)]


def frames_shown(k, sid, pre=''):
    """What the pictures of every frame of a look show, as a line of a card ('' for a look without the switch)."""
    w = k.get('every_frame')
    if not w:
        return ''
    return ('\n- Every frame: %s. Every frame of the shot once (%d frames), small like the strip\'s pictures, row after row in order, eight to a row, each with its '
            'frame number.%s These pictures are for coverage: no frame of the shot is unseen. They do not show a motion at the size of the film: a frame is %d px '
            'wide here and %d px wide in the film.%s'
            % (spoken(frame_names(k, sid, pre)), w['frames'], ' The rows go on from one picture to the next.' if len(w['sheets']) > 1 else '',
               w['sheets'][0]['size'][0] // 8, k['size'][0],
               ' %s.' % inked(k) if w.get('events') or w.get('data') else ''))


def runs_of(frames):
    """Frames in order as words: "5 to 12, 16 to 23 and 30"."""
    runs = []
    for f in frames:
        if runs and f == runs[-1][1] + 1:
            runs[-1][1] = f
        else:
            runs.append([f, f])
    return spoken(['%d to %d' % (a, b) if b > a else '%d' % a for a, b in runs])


def windows_shown(k, sid, pre=''):
    """What the pictures of the windows of a look show, as a line of a card ('' for a look without the switch)."""
    w = k.get('windows')
    if not w:
        return ''
    data = w.get('data') or []
    none = 'The contract places no event in this shot and the data holds none' if with_data(k) else 'The contract places no event in this shot'
    if w.get('every_frame'):                                  # every frame is pictured: no window has a picture of its own
        return ('\n- The windows: the pictures of every frame hold the frames from four before to three after every event %s (%s).'
                % (placed(k), said_both(w['events'], data)) if w.get('events') or data else '\n- %s.' % none)
    whole = ''
    if w.get('whole_in_strip'):
        mine, its = [f for f in w['whole_in_strip'] if f in w['events']], [f for f in w['whole_in_strip'] if f in data]
        both = said_both(mine, its)
        whole = ' %s %s whole window in the strip.' % (both[0].upper() + both[1:], 'has its' if len(mine) + len(its) == 1 else 'have their')
    if not w.get('sheets'):
        return ('\n- The strip shows the frames from four before to three after every event %s: there is no further picture of windows.' % placed(k)
                if w.get('events') or data else '\n- %s: there is no further picture of windows.' % none)
    return ('\n- The windows: %s. For every event %s whose own window (the frames from four before it to three after it) the strip does not '
            'show whole, that window whole, small like the strip\'s pictures: %d frames of the shot (frames %s), row after row in order, eight to a row, '
            'each with its frame number. Windows that meet are one run of neighbours. %s; a bar before a number says that this frame is not the neighbour '
            'of the frame before it.%s%s'
            % (spoken(window_names(k, sid, pre)), placed(k), len(w['frames']), runs_of(w['frames']), inked(k),
               ' The rows go on from one picture to the next.' if len(w['sheets']) > 1 else '', whole))


def rows_shown(k):
    """What the rows for events are, as a sentence of a card ('' for a look without the switch)."""
    if not k.get('rows_for_events'):
        return ''
    return (' A row named `event` is cut around the thing whose own motion changes most at an event %s and that no other row shows at '
            'this size: the frames from three before the event to four after it. Where such events stand close together their frames are one run of '
            'neighbours with a row every eight frames, so a frame is in one such row at most; the numbers below say which events each row is for and '
            'which events no row shows.' % placed(k))


def traces_shown(k):
    """How the look's own strip draws its traces, as words that go on the card's sentence ('' for a look without the switch)."""
    st = k.get('strip')
    if not st:
        return ''
    drawn = [x for x in st.get('traces') or [] if x.get('drawn')]
    if not drawn:
        return ''
    level = sum(1 for x in drawn if x.get('level'))
    return ('. A trace is blue (rising) or orange (falling) only where its value has changed by more than its least size since it last counted a change, '
            'and grey elsewhere: for a value the film is keyed from, the least size is what the film\'s file can hold apart (a millionth of its unit and what '
            'single precision loses at that value); for a value nothing is keyed from, what double precision loses; between two counted changes of one '
            'direction no more than %d frames apart the trace keeps its colour. A value with no such change in the whole shot is one level grey line with its '
            'range written beside it (%d of the %d traces here)' % (st.get('run') or 0, level, len(drawn)))


def beyond_text(got):
    """What the switches below the key put into `out/look/` beyond the strip and the bursts, as lines of ORDERS.md for
    a revision session ('' for looks without them: the file is then as it was)."""
    out = []
    for sid, (_, k) in got.items():
        if frame_names(k, sid):
            out.append('- `%s`: shot %s, every frame of the shot once, small like the strip\'s pictures, eight to a row in order (coverage: they do not show a '
                       'motion at the size of the delivered frame).' % ('`, `'.join(frame_names(k, sid)), sid))
        names = window_names(k, sid)
        if names:
            out.append('- `%s`: shot %s, the whole window (the frames from four before to three after) of every event %s that the strip does '
                       'not show whole, small like the strip\'s pictures; an orange number is a frame at which the contract places an event%s.'
                       % ('`, `'.join(names), sid, placed(k), ', a blue number one at which only the data holds one' if with_data(k) else ''))
        if k.get('strip'):
            out.append('- `%s_strip.png`: its traces are drawn with a least size for a change: a trace is coloured only where its value has changed by more than '
                       'the film\'s file can hold apart, and a level grey line is a value with no such change in the whole shot.' % sid)
        if k.get('rows_for_events'):
            out.append('- In the bursts of shot %s a row named `event` shows an event %s at the size of the delivered frame; `%s_look.json` '
                       '(`rows_for_events`) says which events each row is for and which no row shows.' % (sid, placed(k), sid))
    return '\nWhat `out/look/` holds beyond the strip and the bursts:\n\n' + '\n'.join(out) + '\n' if out else ''


def strip_shows(d):
    """What the strip of a view shows, in the words of a card: (the frames, what the line of pixels below them runs
    through and what the traces run over: the card's own words "a line of pixels" go on with it). kit/motiondraft.py
    draws every frame of a shot of at most 32 frames and runs of eight neighbours of a longer one (timeline.json
    `shown`). Below them it draws a line of pixels with one column a pixel of the strip's width (`size`): through
    every frame only of a shot that has no more frames than that; and a trace of at most TRACES of the values of
    the data that change (`columns`), TRACE_MARGIN columns narrower than the strip, so over every frame only of a
    shot that has no more frames than a trace has columns, and no trace at all where no value changes. A card never
    says more than the view's own record does."""
    t = lib.read_json(d / 'work/out/check/timeline.json')
    n, shown = t.get('frames'), t.get('shown')
    if not (type(n) is int and isinstance(shown, list) and shown and all(type(f) is int and 1 <= f <= n for f in shown) and shown == sorted(set(shown))):
        frames = 'some of the frames of the shot (the view does not say which)'
    elif len(shown) == n:
        frames = 'every frame of the shot (%d)' % n
    else:
        runs = []
        for f in shown:
            if runs and f == runs[-1][1] + 1:
                runs[-1][1] = f
            else:
                runs.append([f, f])
        frames = '%d of the %d frames of the shot (frames %s; no other frame is pictured in it)' % (
            len(shown), n, spoken(['%d to %d' % (a, b) if b > a else '%d' % a for a, b in runs]))
    size, cols = t.get('size'), t.get('columns')
    n = n if type(n) is int and n >= 1 else None
    w = size[0] if n and isinstance(size, list) and len(size) == 2 and all(type(v) is int and v >= 1 for v in size) else None
    if not w:
        below = 'over the shot (the view does not say through how many of its frames)'
    elif n <= w:
        below = 'through every frame of the shot'
    else:
        below = 'through %d of the %d frames of the shot, evenly spaced (the strip is %d pixels wide)' % (w, n, w)
    if not isinstance(cols, list):
        return frames, below + '; the view does not say which values of the data change, so nothing is said here of their traces'
    varying = sum(1 for c in cols if isinstance(c, dict) and (c.get('extent') or 0) > 0)
    if not varying:
        return frames, below + '; no value of the data changes in this shot, so no trace is drawn'
    if not w or w <= TRACE_MARGIN:
        below += ' and the traces of the data over the shot (the view does not say over how many of its frames)'
    elif n <= w - TRACE_MARGIN:
        below += ' and the traces of the data over every frame'
    else:
        below += ' and the traces of the data over the shot, each %d columns wide for its %d frames (not every frame has a column of its own)' % (w - TRACE_MARGIN, n)
    return frames, below + (' (of the %d values of the data that change the first %d have a trace)' % (varying, TRACES) if varying > TRACES else '')


def windows_both(k0, k1):
    """The pictures of the windows of a look and of the look after a change, as a line of the card of a check ('' where
    one of the two has none): the look after shows the frames of the look before."""
    w0, w1 = (k0.get('windows') or {}), (k1.get('windows') or {})
    if not (w0.get('sheets') and w1.get('sheets')):
        return ''
    same = w0.get('frames') == w1.get('frames')
    return ('\n- The windows as it was (%s) and as it is now (%s): %s, small like the strip\'s pictures, row after row in order, each with its frame '
            'number; they are whole windows (the frames from four before to three after) around events as the contract placed them%s before the change. '
            'An orange number is a frame at which the contract of that version places an event%s.'
            % (spoken(window_names(k0, '', 'BEFORE')), spoken(window_names(k1, '', 'AFTER')),
               'the same %d frames of both versions (frames %s)' % (len(w0['frames']), runs_of(w0['frames'])) if same
               else 'frames %s as it was and frames %s as it is now' % (runs_of(w0['frames']), runs_of(w1['frames'])),
               ' and the data held them' if with_data(k0) else '', ', a blue number one at which only its data holds one' if with_data(k0) or with_data(k1) else ''))


def frames_both(k0, k1):
    """The pictures of every frame of a look and of the look after a change, as a line of the card of a check ('' where
    one of the two has none)."""
    if not (frame_names(k0, '') and frame_names(k1, '')):
        return ''
    return ('\n- Every frame as it was (%s) and as it is now (%s): every frame of the shot once, small like the strip\'s pictures, row after row in order, each with '
            'its frame number: coverage, not the size of the film.' % (spoken(frame_names(k0, '', 'BEFORE')), spoken(frame_names(k1, '', 'AFTER'))))


def spoken(names):
    return ', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else ''.join(names)


def asked_of(other):
    """Of which shots the seats answered whether something else got worse, in words for the log."""
    o = other or {}
    return '; '.join(x for x in ('whether something else got worse was answered for %s' % ', '.join(o.get('said_of') or []) if o.get('said_of') else '',
                                 'viewed, not judged: %s' % ', '.join(o['not_judged']) if o.get('not_judged') else '',
                                 'the same pictures as before: %s' % ', '.join(o['same_pictures']) if o.get('same_pictures') else '') if x)


def digests(d, k, sid):
    """The pictures of one look of a shot, as digests: two looks with the same ones show the same thing, byte for byte."""
    return [hashlib.sha256(src.read_bytes()).hexdigest() for src, _ in pictures(d, k, sid)]


def pictures(d, k, sid, pre=''):
    """The strip (the look's own where it drew one), the pictures of every frame and of the windows where it made them
    and every sheet of the bursts, in their order: (file, the name it is given under)."""
    out = d / 'work/out/check'
    return ([(out / ((k.get('strip') or {}).get('file') or 'motion.png'), '%s%s_strip.png' % (pre, sid))]
            + [(out / s['file'], name) for s, name in zip((k.get('every_frame') or {}).get('sheets') or [], frame_names(k, sid, pre))]
            + [(out / s['file'], name) for s, name in zip((k.get('windows') or {}).get('sheets') or [], window_names(k, sid, pre))]
            + [(out / s['file'], name) for s, name in zip(k.get('sheets') or [], sheet_names(k, sid, pre))])




# ---------------------------------------------------------------- findings
def numbers(t):
    """The numbers of a thing a later look is compared by."""
    if not t or not t.get('found') or t['kind'] == 'carrier':
        return None
    w, o, i = t.get('whole') or {}, t.get('own') or {}, t.get('own_in_window') or {}
    return dict(width=w.get('width'), height=w.get('height'), inside=t.get('inside'), own_travel=o.get('travel'), own_step_max=o.get('step_max'),
                own_step_rms=o.get('step_rms'), travel=w.get('travel'), surface_travel=w.get('surface_travel'),
                window_travel=i.get('travel'), window_step_max=i.get('step_max'), first_in=t.get('first_in'), last_in=t.get('last_in'))


def thing_of(k, name):
    if name == 'camera':
        c = k['camera']
        m = c.get('near') if (c.get('near') or {}).get('seen') else c.get('far')
        return dict(name='camera', kind='camera', found=True, whole=m, own=m)
    return next((t for t in k['things'] if t['name'] == name and t['kind'] != 'carrier'), None)


def same(a, b):
    """Are two sets of numbers of a thing the same to six digits (the motion of the thing did not change)?"""
    if a is None or b is None:
        return None
    return all((a[key] is None and b.get(key) is None) or (a[key] is not None and b.get(key) is not None
               and abs(a[key] - b[key]) <= 1e-6 * max(1.0, abs(a[key]), abs(b[key]))) for key in a)


def measured(sid, k):
    """What the contract's own numbers decide, without a seat: a target smaller than its `min_px` (the box of the
    thing, an upper bound of what it covers, in pixels of a 3840 frame, as kit/pilots/probe.py counts), and a
    target of which nothing is inside the frame at any frame of its window."""
    rows = []
    for t in k['things']:
        if t['kind'] != 'target' or not t.get('found'):
            continue
        w = t.get('in_window') or t.get('whole') or {}
        span = t.get('window') or [1, k['frames']]
        if t.get('min_px') and w.get('box_uhd') is not None and w['box_uhd'] < t['min_px']:
            rows.append(dict(shot=sid, thing=t['name'], frames=span, owner='plan', by='rule', check=dict(field='box_uhd', least=t['min_px']),
                             problem='%s covers at most %d px of a 3840 frame (its box) in frames %d to %d; the contract asks for at least %s.'
                                     % (t['name'], w['box_uhd'], span[0], span[1], t['min_px']),
                             ask='Bring it to at least %s px of a 3840 frame: a closer camera, a longer lens or a larger body.' % t['min_px'],
                             question='Does %s cover at least %s px of a 3840 frame in frames %d to %d?' % (t['name'], t['min_px'], span[0], span[1])))
        if (t.get('edges_in_window') or t).get('inside_most') == 0:
            rows.append(dict(shot=sid, thing=t['name'], frames=span, owner='plan', by='rule', check=dict(field='inside_most', above=0),
                             problem='Nothing of %s is inside the frame in any frame of %d to %d, where the contract wants it seen.' % (t['name'], span[0], span[1]),
                             ask='Frame it: move or turn the camera, or move the event to where the camera looks.',
                             question='Is %s inside the frame in frames %d to %d?' % (t['name'], span[0], span[1])))
    return rows


def passes(check, t):
    """Does a thing of a look now meet what a rule's finding asked of it? None when the look cannot say."""
    t = t or {}
    w = dict(t.get('in_window') or t.get('whole') or {}, inside_most=(t.get('edges_in_window') or t).get('inside_most'))
    v = w.get(check['field'])
    if v is None:
        return None
    return v >= check['least'] if 'least' in check else v > check['above']


def unanswered(answers):
    """Of the seats that were asked ({seat name: (sid, model, answer or None)}), those that left no answer: {seats:
    their names, not_judged: the shots of which no seat answered}. A seat without an answer is not a seat without a
    finding: it found nothing and it cleared nothing, and a shot of which no seat answered is viewed, not judged
    (the word of Look.check for a revision)."""
    quiet = sorted(name for name, (_, _, a) in answers.items() if not isinstance(a, dict) or not a)
    heard = {sid for name, (sid, _, _) in answers.items() if name not in quiet}
    return dict(seats=quiet, not_judged=sorted({sid for sid, _, _ in answers.values()} - heard))


def heard_from(answers, quiet):
    """Who the findings of a look come from, in words for the log: the seats that were asked when every one of them
    answered (the words as they were), else how many answered of how many were asked, and which shots nobody judged."""
    if not quiet['seats']:
        return '%d seat(s)' % len(answers)
    return '%d of the %d seat(s) that were asked (no answer from %s%s)' % (
        len(answers) - len(quiet['seats']), len(answers), ', '.join(quiet['seats']),
        '; viewed, not judged: %s' % ', '.join(quiet['not_judged']) if quiet['not_judged'] else '')


def collect(station, got, answers, earlier=()):
    """The findings of one look: the program's, then the seats' in the order of their seriousness, a thing and an
    owner that two seats name as one finding raised by both. earlier: the findings of another station that are
    still open: what the program stated there of the same thing is not stated a second time. Returns (the
    findings, the keys of the earlier ones that the program found again, the seats that left no answer and the
    shots that nobody judged: unanswered())."""
    rows, again = [], []
    for sid, (_, k) in got.items():
        for r in measured(sid, k):
            old = next((e for e in earlier if e.get('by') == 'rule' and e['shot'] == sid and e['thing'] == r['thing'] and e.get('check') == r['check']), None)
            if old:
                again.append(old['key'])
            else:
                rows.append(dict(r, raised_by=['rule']))
    ranked, quiet = [], unanswered(answers)
    for name, (sid, model, a) in sorted(answers.items()):
        if name in quiet['seats']:                            # no answer: no finding of this seat, and no word that it found none
            continue
        for i, f in enumerate(a.get('findings') or []):
            if isinstance(f, dict) and f.get('owner') in REACH and str(f.get('problem') or '').strip():
                ranked.append((i, name, sid, f))
    for i, name, sid, f in sorted(ranked, key=lambda r: (r[0], r[1])):
        thing = str(f.get('thing') or '').strip()
        thing = '' if thing == 'frame' else thing             # the whole picture: no line of the numbers
        old = next((r for r in rows if thing and r['shot'] == sid and r['thing'] == thing and r['owner'] == f['owner']), None)
        if old:
            old['raised_by'].append(name)
            old.setdefault('also', []).append(dict(by=name, problem=f['problem'], ask=f.get('ask'), question=f.get('question')))
            continue
        fr = [int(v) for v in (f.get('frames') or []) if isinstance(v, int) and not isinstance(v, bool)][:2]
        rows.append(dict(shot=sid, thing=thing, frames=fr or None, owner=f['owner'], by='seat', raised_by=[name], rank=i + 1,
                         problem=' '.join(str(f['problem']).split()), ask=' '.join(str(f.get('ask') or '').split()),
                         question=' '.join(str(f.get('question') or '').split()) or 'Is this gone: %s' % ' '.join(str(f['problem']).split())))
    for n, r in enumerate(rows, 1):
        k = got[r['shot']][1]
        t = thing_of(k, r['thing']) if r['thing'] else None
        r.update(key='%s%d' % (station, n), reach=REACH[r['owner']], numbers=numbers(t) if t and r['thing'] != 'camera' else
                 ({key: (t['whole'] or {}).get(key) for key in ('step_rms', 'step_max', 'travel')} if t else None),
                 channel=(t or {}).get('channel'))
    return rows, again, quiet


def verify(station, r):
    """How a cure of a finding is shown, in the form of the items a check raises with its reach (the proof's:
    dict(rule, ...)): the program's numbers of the thing, made again through the plan's camera on the version that
    goes on (kit/motionsee.py, the view of this module). `check`: the number the contract itself decides (a field
    of the look and its least value), which the program alone answers. `fields`: the numbers that were stated with
    a seat's finding; they are the evidence of a change, and the seats' question is still asked."""
    out = dict(rule=SOURCE, station=station, shot=r['shot'], program='kit/motionsee.py')
    if r.get('thing'):
        out['thing'] = r['thing']
    if r.get('frames'):
        out['frames'] = r['frames']
    if r.get('check'):
        out['check'] = r['check']
    elif r.get('numbers'):
        out['fields'] = sorted(k for k, v in r['numbers'].items() if v is not None)
    return out


def answer(item, look):
    """The answer of the program to an item of this module on another version: `look` is the look.json a view of
    that version left (Look.views). {outcome: cured | still there | unverified, reason, numbers}: cured or still
    there only where the item names a number the contract decides (`verify_by.check`); every other item is a
    seat's question, which a program's numbers do not answer (unverified, with the numbers of the thing now)."""
    vb = (item or {}).get('verify_by') or {}
    if vb.get('rule') != SOURCE or not isinstance(look, dict):
        return dict(outcome='unverified', reason='not an item of the look at the motion, or no view of the version', numbers=None)
    t = thing_of(look, vb['thing']) if vb.get('thing') else None
    now = (numbers(t) if vb.get('thing') != 'camera' else {key: (t['whole'] or {}).get(key) for key in ('step_rms', 'step_max', 'travel')}) if t else None
    if vb.get('check'):
        ok = passes(vb['check'], t)
        c = vb['check']
        what = '%s of %s %s %s' % (c['field'], vb.get('thing'), 'at least' if 'least' in c else 'above', c.get('least', c.get('above')))
        if ok is None:
            return dict(outcome='unverified', reason='the view of this version does not state %s' % what, numbers=now)
        return dict(outcome='cured' if ok else 'still there', reason='the program\'s number on this version: %s is %s' % (what, 'met' if ok else 'not met'), numbers=now)
    return dict(outcome='unverified', reason='a seat\'s question: the program gives the numbers of the thing on this version, not the answer', numbers=now)


def needs(r):
    """The locked result a cure of a finding needs, in the ledger's words (checks/closing.py `open_reason.needs`)."""
    return ['data:' + r['channel']] if r['reach'] == 'data' and r.get('channel') else [r['reach']] if r['reach'] != 'shot' else []


# ---------------------------------------------------------------- the record, the ledger, the advice
class Look:
    """One station of one run."""

    def __init__(self, ns, station):
        self.ns, self.station = ns, station
        self.cfg = ns['CFG']

    def begin(self):
        """The station's record (a scheduler started again looks again: the station keeps its first time)."""
        self.run = Path(self.ns['RUN'])
        self.dir = self.run / FOLDER / self.station
        old = lib.read_json(self.dir / 'record.json', {}) or {}
        self.rec = dict(station=self.station, mode=mode(self.cfg), at=old.get('at') or dict(stage=self.ns['NOW'].get('stage'), min=round((time.time() - lib.C.T0) / 60, 1)),
                        shots={}, seats={}, findings=[], rounds=[], handed={})
        self.ledger = closure.mode(self.cfg) != 'off'

    def save(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        lib.write_json(self.dir / 'record.json', self.rec)

    def rel(self, p):
        return str(Path(p).relative_to(self.run))

    # ------------------------------------------------------------ the views and the seats
    def views(self, tag, files, pin, shots, before=None):
        """One code task per led shot: {sid: (task folder, look.json)} or None when a view is missing. before: {sid:
        look.json file of an earlier look}: the new look then shows the same rows of bursts."""
        asked, beyond = more(self.cfg), []
        if asked:                                               # the switches below the key: a file beside the contract says what this view is to make
            self.dir.mkdir(parents=True, exist_ok=True)
            lib.write_json(self.dir / 'look_more.json', asked)
            beyond = [(self.dir / 'look_more.json', 'out/look_more.json')]
        work = {sid: self.ns['code_task']('look_%s_%s' % (tag, sid), list(files) + ([(before[sid], 'out/look_before.json')] if before else []) + beyond,
                                     CMD % sid, minutes=self.cfg['set_min']) for sid in shots}
        self.ns['wait']([d.name for d in work.values()])
        got = {}
        for sid, d in work.items():
            k = evidence.admit(d, lambda out: inspect(out, shots[sid], pin, asked))
            if not k:
                lib.log('motion look: no view from', d.name, '(see out/look.log); the look is left out')
                return None
            got[sid] = (d, k)
        return got

    def ask(self, tag, shots, got):
        """The seats' answers about one look: {seat name: (sid, model, answer or None)}."""
        seats = []
        for sid, (d, k) in got.items():
            s = shots[sid]
            moves = ['- must be seen: %s' % x for x in s.get('must_see') or []] + ['- moves: %s' % x for x in s.get('moves') or []]
            moves += ['- event at frame %s: %s' % (e.get('frame'), e.get('what') or e.get('kind')) for e in s.get('events') or [] if isinstance(e, dict)]
            frames, below = strip_shows(d)
            prompt = self.ns['jprompt']('MOTIONLOOK.md', OPEN=OPEN_TEXT[self.station], INTENT=s.get('intent', ''), MOVES='\n'.join(moves) or '- nothing is listed',
                                   STRIP='%s_strip.png' % sid, SHOWN=frames, BELOW=below + traces_shown(k), WINDOWS=frames_shown(k, sid) + windows_shown(k, sid), ROWS=rows_shown(k),
                                   SHEET=spoken(sheet_names(k, sid)) or 'No picture', SIZE='%d x %d px' % tuple(k['size']),
                                   SHEETS=(' The rows go on from one picture to the next: these %d pictures are the rows of one look, each row whole in '
                                           'one of them, and the numbers below say which.' % len(k['sheets'])) if len(k.get('sheets') or []) > 1 else '',
                                   NOSHEET='' if k.get('sheets') else ' (There are no bursts for this shot: the program found nothing to cut out.)',
                                   TABLE=table(k))
            for i, model in enumerate(seat_models(self.cfg)):
                seat = ('mlook_%s_%s_%s' % (tag, sid, model), prompt, pictures(d, k, sid), 'motionlook_schema.json', model)
                self.ns['judge'](*seat[:4], minutes=self.cfg['judge_min'], model=model)
                seats.append((sid, seat))
        answers = self.ns['judged']([seat for _, seat in seats], minutes=self.cfg['judge_min'])
        return {seat[0]: (sid, seat[4], answers.get(seat[0])) for sid, seat in seats}

    def first(self, tag, files, pin, shots):
        """The look itself: views, seats, findings. None when there is no view."""
        got = self.views(tag, files, pin, shots)
        if not got:
            self.rec['why'] = 'no view'
            self.save()
            return None, []
        answers = self.ask(tag, shots, got)
        for sid, (d, k) in got.items():
            self.rec['shots'][sid] = dict(view=d.name, look=self.rel(d / 'work/out/check/look.json'), strip=self.rel(pictures(d, k, sid)[0][0]),
                                          bursts=[self.rel(d / 'work/out/check' / s['file']) for s in k.get('sheets') or []], pin=k.get('pin'),
                                          seconds=k.get('seconds'), stills=k.get('stills'),
                                          **({'windows': [self.rel(d / 'work/out/check' / s['file']) for s in k['windows']['sheets']]} if k.get('windows') else {}),
                                          **({'every_frame': [self.rel(d / 'work/out/check' / s['file']) for s in k['every_frame']['sheets']]} if k.get('every_frame') else {}),
                                          **({'more': k['more']} if k.get('more') else {}))
        for name, (sid, model, a) in answers.items():
            self.rec['seats'][name] = dict(shot=sid, model=model, answer=a)
        earlier = [r for st in STATIONS if st != self.station
                   for r in (lib.read_json(self.run / FOLDER / st / 'record.json', {}) or {}).get('findings') or [] if not r.get('cured')]
        rows, again, quiet = collect(self.station, got, answers, earlier)
        self.rec['findings'], self.rec['again'] = rows, again
        if quiet['seats']:                                      # only then: a look that every seat answered leaves the record it left before
            self.rec['no_answer'] = quiet
        self.rec['said_no'] = sorted({q for _, _, a in answers.values() for q in QUESTIONS if (a or {}).get(q) == 'no'})
        self.save()
        self.items(rows)
        lib.log('motion look at station %s: %d finding(s) from %s and the program: %s' % (
            self.station, len(rows), heard_from(answers, quiet), '; '.join('%s %s (%s)' % (r['key'], r['thing'] or '-', r['reach']) for r in rows) or 'none'))
        return got, rows

    def items(self, rows):
        """Every finding is an item of the ledger, open, born with its reach, who gave it (`reach_by`: this look, not
        an author's label: nobody is asked to check a label) and how its cure is shown (`verify_by`)."""
        if not self.ledger:
            return
        for r in rows:
            it = closure.add(self.run, SOURCE, r['shot'], r['key'], r['problem'], frames=r['frames'], kind='motion', reach=r['reach'],
                             reach_by=SOURCE, verify_by=verify(self.station, r), found_by=r['by'], asks=r['ask'], question=r['question'], raised_by=r['raised_by'], station=self.rec['at'],
                             evidence=[self.rel(self.dir / 'record.json')] + [v for v in (*(self.rec['shots'][r['shot']].get('bursts') or []),
                                                                                        self.rec['shots'][r['shot']].get('strip')) if v],
                             **({'thing': r['thing']} if r['thing'] else {}), **({'rank': r['rank']} if r.get('rank') else {}),
                             open_reason=dict({'class': 'upstream_not_offered'}, detail='named before the lock at station %s; no order was given for it'
                                              % self.station, needs=needs(r)))
            r['id'] = it['id']

    def left(self, r, cls, detail, **more):
        r['open_reason'] = dict({'class': cls}, detail=detail, needs=needs(r))
        if self.ledger and r.get('id'):
            closure.add(self.run, SOURCE, r['shot'], r['key'], r['problem'], frames=r['frames'], open_reason=r['open_reason'], **more)

    def cured(self, r, res, tag, new_look):
        """A kept revision cured this finding ON THE BLOCKOUT. That decides which version of the motion goes on; it
        closes nothing: no locked shot exists yet, and a finding is closed by a look at the picture that is delivered
        (the ledger's standard). The item stays open with the record of the cure and the program's numbers of before
        and after as a fact, and is put to the triage seat of its shot with the shot's other open findings once the
        shot is locked."""
        r['cured'] = True
        r['cure'] = closing(r, res, tag, new_look)
        r['open_reason'] = dict({'class': 'unverified'}, needs=[], detail=(
            'the revision %s was taken for it before the lock: %d of %d seats that did not make the change find it cured on the blockout; '
            'its question has not been asked of a locked shot' % (tag, res['margin']['for'], res['margin']['asked'])))
        # The ledger hears of it when the look ends (ends()): only then is it known which version goes on.

    def ends(self, chosen):
        """The look ends with a verdict: `chosen` is the version of the motion that goes on. An answer belongs to the
        version it was asked of. A cure that was asked of the version that goes on is written to the ledger now,
        with its fact line. A cure that was asked of an earlier revision, which a later one replaced, is not carried
        to the version that goes on: its item stands open and says so. A shot that a kept revision changed and that
        was not judged (no answer, or "cannot tell") is an open item of its own, so that the stages after this one meet it. The cures and those
        items enter the ledger in one step, the last of the look: a failure before it leaves no cure in the ledger."""
        rows = []
        for r in self.rec['findings']:
            if not r.get('cure'):
                continue
            c = r['cure']
            if c['asked_of']['version'] != chosen:
                r['cured'], r['cure_not_carried'] = False, r.pop('cure')
                self.left(r, 'unverified', 'round %d: %d of %d seats found it cured on the revision %s; %s goes on, and this question was not asked of it'
                          % (r['round']['round'], c['margin']['for'], c['margin']['asked'], c['asked_of']['version'], chosen), handed=c['asked_of']['version'])
            elif self.ledger and r.get('id'):
                show = lambda n: json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in (n or {}).items() if v is not None})
                fact = ('Before this shot was built the motion was revised for this (%s).%s' % (chosen, (
                    ' A program\'s numbers of %s on the blockout, in pixels of the delivered frame: before %s; after %s.'
                    % (r['thing'], show(r.get('numbers')), show(r.get('after')))) if r.get('numbers') and r.get('after') else ''))
                rows.append(dict(source=SOURCE, shot=r['shot'], key=r['key'], text=r['problem'], frames=r['frames'], handed=chosen, cure=c, fact=fact,
                                 open_reason=r['open_reason']))
        for rnd in self.rec['rounds']:
            for sid in (rnd.get('kept') and (rnd.get('else') or {}).get('not_judged')) or []:
                text = ('The motion of this shot was changed by the look\'s revision %s (station %s, round %d) and was not judged at the look: '
                        'of the seats that were asked whether something of it got worse, at least one left no answer or could not tell.'
                        % (rnd['session'], self.station, rnd['round']))
                key = '%s_changed%d' % (self.station, rnd['round'])
                self.rec.setdefault('not_judged', []).append(dict(shot=sid, key=key, round=rnd['round'], version=rnd['session'], id=closure.ident(SOURCE, sid, key)))
                rows.append(dict(source=SOURCE, shot=sid, key=key, text=text, kind='motion', reach=self.station, reach_by=SOURCE, found_by='rule',
                                 verify_by=dict(rule=SOURCE, station=self.station, shot=sid, program='kit/motionsee.py'),
                                 question='Is the motion of this shot at least as good as it was before the revision %s?' % rnd['session'],
                                 raised_by=['rule'], station=self.rec['at'], handed=rnd['session'],
                                 evidence=[self.rel(self.dir / 'record.json')],
                                 open_reason=dict({'class': 'unverified'}, needs=[], detail='changed by the look\'s revision, not judged at the look '
                                                  '(round %d, version %s)' % (rnd['round'], rnd['session']))))
        self.rec['chosen'] = chosen
        self.save()
        if self.ledger and rows:
            closure.add_many(self.run, rows)

    def void(self, e, in_use):
        """The look failed inside: it ends without a verdict. What stood before the look is in use (the caller's own
        values; at station plan hand/ was put back first), so nothing was revised for any finding: every item of
        this look is open and says so, no round counts as kept, and the record says how the look ended."""
        if not hasattr(self, 'rec'):
            return None
        try:
            why = 'the look ended without a verdict (%s); %s is in use, as before the look' % (repr(e)[:200], in_use)
            self.rec.update(ended='without a verdict', failure=repr(e)[:300], chosen=in_use)
            for rnd in self.rec['rounds']:
                if rnd.get('kept'):
                    rnd.update(kept=False, voided=True, why='%s; %s' % (rnd.get('why'), why))
                elif not rnd.get('why'):                        # the round in which it failed
                    rnd['why'] = why
            for r in self.rec['findings']:
                if r.pop('cure', None):
                    r['cured'] = False
                if r.get('round'):
                    r['round']['kept'] = False
                self.left(r, 'unverified', why)
            self.save()
        except Exception as e2:                                 # the ledger holds no cure of this look (ends() is its last step): what it says is old, not false
            lib.log('motion look: the record of a look that ended without a verdict could not be written:', repr(e2)[:300])
        return dict(mode=mode(self.cfg), record=self.rel(self.dir / 'record.json'), ended='without a verdict', why=repr(e)[:300], chosen=in_use, rounds=[])

    def text(self, rows, got):
        """The look as a note for a session: the findings with their owners, and where the pictures are."""
        out = ['# A look at the motion before it is fixed (station %s)' % self.station, '',
               OPEN_TEXT[self.station][0].upper() + OPEN_TEXT[self.station][1:], '']
        quiet = self.rec.get('no_answer') or {}              # the seats that were asked and left no answer (unanswered()): nothing is said in their name
        if quiet:
            n, m = len(quiet['seats']), len(self.rec['seats'])
            out += ['%d of the %d seat(s) that were asked left no answer (%s): %s.%s' % (
                n, m, ', '.join(quiet['seats']), 'no seat judged this look' if n == m else 'what follows is not their word',
                ' Viewed, not judged: shot%s %s.' % ('' if len(quiet['not_judged']) == 1 else 's', spoken(quiet['not_judged'])) if quiet['not_judged'] else ''), '']
        if not rows:
            out.append('The seats and the program found nothing to change in the motion.' if not quiet else
                       'The program found nothing to change in the motion by its own numbers; no seat said so.' if len(quiet['seats']) == len(self.rec['seats']) else
                       'The seats that answered and the program found nothing to change in the motion.')
        for r in rows:
            out += ['## %s  %s, shot %s%s' % (r['key'], r['thing'] or 'the shot', r['shot'], ', frames %d to %d' % tuple(r['frames']) if r['frames'] and len(r['frames']) == 2 else ''),
                    '', r['problem'], '', '- asked: ' + (r['ask'] or '-'), '- gone when: ' + r['question'],
                    '- who can cure it: %s (%s)' % (r['reach'], 'the simulation' if r['reach'] == 'data' else 'the plan: the lead' if r['reach'] == 'plan'
                                                    else 'a size the data and the set share' if r['reach'] == 'set' else 'the author of the shot'),
                    '- raised by: ' + ', '.join(r['raised_by'])]
            if r.get('numbers'):
                out.append('- the program\'s numbers: ' + json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r['numbers'].items() if v is not None}))
            out.append('')
        return '\n'.join(out)

    def tell(self, rows, got):
        """The station's report. Where a tree has the notes for sessions at work (checks/advice.py, config `advice`)
        the same text is one note of source `motion_look` for the sessions at work and to come, through the
        scheduler's ADVICE.tell. This tree's scheduler has no such name, so none is read: the join sets `adv` to
        self.ns['ADVICE'] and declares the name in tests/more/core_api.py."""
        adv = None
        note = None
        if adv is not None and rows:
            e = adv.tell('motion_look', self.station, 'a look at the motion before it is fixed, station %s' % self.station, self.text(rows, got), later=True)
            note = (e or {}).get('file')
        self.rec['handed']['advice'] = note
        (self.dir / 'REPORT.md').write_text(self.text(rows, got) + '\n')
        self.save()
        return note

    # ------------------------------------------------------------ a revision is looked at again
    def orders_text(self, k, orders):
        out = ['# Orders of the look at the motion, round %d' % k, '',
               'Each order is one problem that only your change can cure before the motion is fixed. The pictures and numbers '
               'they rest on are in `out/look/`.', '']
        for r in orders:
            out += ['## %s  %s, shot %s%s' % (r['key'], r['thing'] or 'the shot', r['shot'], ', frames %d to %d' % tuple(r['frames']) if r['frames'] and len(r['frames']) == 2 else ''),
                    '', r['problem'], '', '- asked: ' + (r['ask'] or '-'), '- it is cured when: ' + r['question']]
            if r.get('numbers'):
                out.append('- measured now: ' + json.dumps({key: (round(v, 2) if isinstance(v, float) else v) for key, v in r['numbers'].items() if v is not None}))
            for a in r.get('also') or []:
                out.append('- another seat on the same thing: %s (asked: %s)' % (a['problem'], a.get('ask') or '-'))
            out.append('')
        return '\n'.join(out) + '\n'

    def material(self, k, orders, got):
        """ORDERS.md and what the look saw, as files of a revision session."""
        d = self.dir / ('r%d' % k)
        d.mkdir(parents=True, exist_ok=True)
        (d / 'ORDERS.md').write_text(self.orders_text(k, orders) + beyond_text(got))
        files = [(d / 'ORDERS.md', 'out/ORDERS.md')]
        for sid, (v, look) in got.items():
            files += [(src, 'out/look/' + name) for src, name in pictures(v, look, sid)] + [(v / 'work/out/check/look.json', 'out/look/%s_look.json' % sid)]
        return files

    def check(self, k, orders, got, new, shots, author):
        """The seats' and the program's verdict on a revision: {key: dict(outcome, ...)}, what else got worse, and of
        which shots that was asked. Every order is asked of the new look with its own question, by at least two
        seats that did not make the change, with the pictures of before and after laid out the same way and the
        numbers of both. Every led shot whose pictures are not those of before, byte for byte, is put to the seats,
        with an order or without: a revision moves every shot its data leads, and "nothing else got worse" is said
        only of a shot of which every seat that was asked answered yes or no. A seat that leaves no answer and a
        seat that cannot tell give no verdict: the shot is viewed, not judged (`else`: said_of | not_judged |
        same_pictures)."""
        seats, asked, other = [], {}, dict(said_of=[], not_judged=[], same_pictures=[])
        for sid in sorted(new):
            (d0, k0), (d1, k1) = got[sid], new[sid]
            mine = [r for r in orders if r['shot'] == sid]
            if not mine and digests(d0, k0, sid) == digests(d1, k1, sid):
                other['same_pictures'].append(sid)
                continue
            lines = [] if mine else ['None was stated for this shot: `items` is an empty list. The change was made for a problem of the motion '
                                     'that this shot shows too; answer `rest` for this shot.', '']
            for n, r in enumerate(mine, 1):
                t1 = thing_of(k1, r['thing']) if r['thing'] else None
                r['after'] = (numbers(t1) if r['thing'] != 'camera' else {key: (t1['whole'] or {}).get(key) for key in ('step_rms', 'step_max', 'travel')}) if t1 else None
                r['unchanged'] = same(r.get('numbers'), r['after'])
                lines += ['V%d  %s (shot %s%s)' % (n, r['thing'] or 'the shot', sid, ', frames %d to %d' % tuple(r['frames']) if r['frames'] and len(r['frames']) == 2 else ''),
                          '    the problem: ' + r['problem'], '    what was asked: ' + (r['ask'] or '-'), '    the question: ' + r['question'],
                          '    numbers before: ' + json.dumps(r.get('numbers')), '    numbers after:  ' + json.dumps(r['after']),
                          *(['    The numbers of this thing are the same to six digits: its motion did not change.'] if r['unchanged'] else []), '']
            prompt = self.ns['jprompt']('MOTIONLOOK_CHECK.md', ITEMS='\n'.join(lines), BEFORE_SHOWN=strip_shows(d0)[0], AFTER_SHOWN=strip_shows(d1)[0],
                                        WINDOWS=frames_both(k0, k1) + windows_both(k0, k1),
                                        BEFORE=spoken(sheet_names(k0, '', 'BEFORE')) or 'no picture', AFTER=spoken(sheet_names(k1, '', 'AFTER')) or 'no picture',
                                        NOSHEET='' if k0.get('sheets') and k1.get('sheets') else ' (There are no bursts of one of the two versions.)')
            pics = [(src, name.replace(sid + '_', '')) for src, name in pictures(d0, k0, sid, 'BEFORE_') + pictures(d1, k1, sid, 'AFTER_')]
            for i, model in enumerate(seat_models(self.cfg, panel=2)):
                seat = ('mlookv%d_%s_%s_%s%s' % (k, self.station, sid, model, i + 1 if seat_models(self.cfg, 2).count(model) > 1 else ''), prompt, pics,
                        'motionlook_check_schema.json', model)
                self.ns['judge'](*seat[:4], minutes=self.cfg['judge_min'], model=model)
                seats.append(seat)
                asked.setdefault(sid, []).append(seat[0])
        answers = self.ns['judged'](seats, minutes=self.cfg['judge_min'])
        out, rest = {}, []
        for sid, names in asked.items():
            mine = [r for r in orders if r['shot'] == sid]
            other['said_of' if all((answers.get(name) or {}).get('rest') in ('no', 'yes') for name in names) else 'not_judged'].append(sid)   # "cannot tell" is no verdict
            for name in names:
                a = answers.get(name) or {}
                if a.get('rest') == 'yes':
                    rest.append('%s: %s' % (name, ' '.join(str(a.get('rest_reason') or '').split())[:300]))
            for n, r in enumerate(mine, 1):
                said = {name: next((x for x in ((answers.get(name) or {}).get('items') or []) if isinstance(x, dict) and x.get('id') == 'V%d' % n), None) for name in names}
                votes = [(x or {}).get('outcome') for x in said.values()]
                out[r['key']] = dict(verdict(votes, r, thing_of(new[sid][1], r['thing']) if r['thing'] else None, author, names),
                                     seats={name: x for name, x in said.items()})
        return out, rest, other

    # ------------------------------------------------------------ station data: in Sim.decide(), before Sim.keep
    def at_data(self, sim, win, review, rows, runs):
        """The simulation that is about to be taken is looked at; with `act` it may be revised once more. Returns the
        candidate to keep (the same, or the revision that replaced it) and the review record with a block `look`."""
        rows0, runs0 = list(rows), dict(runs)
        try:
            return self.data(sim, win, review, rows, runs)
        except (lib.QuestionChanged, lib.MemoryShort, self.ns['Refused']):     # MemoryShort: on a `local` run a render of the look did not fit its GPU (lib.wait). Like a refusal, the scene stops and waits: the look is not "left out"
            raise
        except Exception as e:                                  # unverified = revert: what stood before the look is what goes on, and every record says so
            lib.log('motion look at station data left out:', repr(e)[:300])
            rows[:] = rows0
            runs.clear()
            runs.update(runs0)
            block = self.void(e, win['name'] if win else 'lead')
            return win, dict(review, look=block) if block else review

    def data(self, sim, win, review, rows, runs):
        import simlane
        cfg = self.cfg
        self.begin()
        con = lib.read_json(self.ns['HAND'] / 'contracts.json')
        shots = led(con)
        src = runs[win['name']] / 'work' / 'out' if win else sim.store / 'seed'
        pin = dict(win['pin']) if win else simlane.pinmap(src)
        name = win['name'] if win else 'lead'
        files = sim.plain() + [(src / rel, 'out/' + rel) for rel in pin]
        got, found = self.first(name, files, pin, shots)
        block = dict(mode=mode(cfg), record=self.rel(self.dir / 'record.json'), looked_at=name, findings=[r['key'] for r in found], rounds=[],
                     **({'no_answer': self.rec['no_answer']} if self.rec.get('no_answer') else {}))      # report or act: a look nobody answered is viewed, not judged
        if got is None:
            return win, dict(review, look=dict(block, why='no view'))
        self.tell(found, got)
        for k in range(1, rounds(cfg) + 1):
            orders = [r for r in found if r['reach'] in OPEN_AT['data'] and not r.get('cured')]
            if not win or not orders:
                break
            nm = 'sim_look%d' % k
            model = 'claude' if win['name'] == simlane.CANDS[-1] and cfg['fable'] and int(cfg['sim_cands']) > 1 else 'codex'
            notes = self.ns['S'] / win['name'] / 'work' / 'out' / 'SIM_NOTES.md'
            given = files + self.material(k, orders, got) + ([(notes, 'out/SIM_NOTES.md')] if notes.is_file() else [])
            ns = self.ns
            text = (ns['scene']() + ns['role']('SIM.md', SIM_MIN='%g' % minutes(cfg), TAG='look%d' % k, SIM_RUN_S=sim.each())
                    + lib.fill((self.ns['ROLES'] / 'SIM_LOOK.md').read_text(), **dict(sim.fills(), LOOK_MIN='%g' % minutes(cfg), SIM_RUN_S=sim.each())))
            d = self.ns['session'](nm, text, 'sim look%d' % k, files=given, model=model)
            self.ns['prod'](nm, d, minutes(cfg), model=model)
            self.ns['wait']([nm])
            rnd = dict(round=k, orders=[r['key'] for r in orders], session=nm, simrun='simrun_look%d' % k, kept=False)
            self.rec['rounds'].append(rnd)
            block['rounds'].append(rnd)
            out = d / 'work' / 'out'
            v = None
            if not evidence.admit(d):
                rnd['why'] = 'the revision session did not end well'
            elif not lib.compiles(out / simlane.PROGRAM):
                rnd['why'] = 'the revision left no out/%s that compiles' % simlane.PROGRAM
            else:
                handed_in = simlane.pinmap(out)
                run = self.ns['code_task'](rnd['simrun'], sim.plain() + [(out / simlane.PROGRAM, 'out/' + simlane.PROGRAM)], sim.cmd(), **sim.kw())
                self.ns['wait']([rnd['simrun']])
                v = sim.verdict(run, handed_in)                # the lane's own admission, unchanged: two runs, the same bytes, fit for the contract
                rnd['admission'] = dict(ok=v['ok'], why=v['why'])
                if not v['ok']:
                    rnd['why'] = 'the revision did not pass the scheduler\'s runs: %s' % v['why']
                elif v['pin'] == pin:
                    rnd['why'] = 'the revision gives the bytes of the version before: nothing changed'
            new = None
            if v and v['ok'] and v['pin'] != pin:
                new_files = sim.plain() + [(run / 'work' / 'out' / rel, 'out/' + rel) for rel in v['pin']]
                new = self.views(nm, new_files, v['pin'], shots, before={sid: g[0] / 'work/out/check/look.json' for sid, g in got.items()})
                if new is None:
                    rnd['why'] = 'no view of the revision'
            if new is None:
                for r in orders:
                    self.left(r, 'unverified', 'round %d: %s' % (k, rnd['why']), handed=nm)
                self.save()
                lib.log('motion look: round', k, 'is not kept:', rnd['why'])
                continue
            results, rest, rnd['else'] = self.check(k, orders, got, new, shots, nm)
            rnd['outcomes'] = {key: dict(outcome=x['outcome'], why=x['why'], margin=x['margin']) for key, x in results.items()}
            rnd['rest'] = rest
            worse = [key for key, x in results.items() if x['outcome'] == 'worse'] + (['something else of the motion (%s)' % '; '.join(rest)] if rest else [])
            cured = [key for key, x in results.items() if x['outcome'] == 'cured']
            rnd['kept'] = bool(cured) and not worse
            rnd['why'] = ('cured: %s' % ', '.join(cured) if rnd['kept'] else 'worse after the revision: %s' % '; '.join(worse) if worse
                          else 'no order was found cured: %s' % ', '.join('%s %s' % (key, x['outcome']) for key, x in sorted(results.items())))
            for r in orders:
                x = results[r['key']]
                r['round'] = dict(round=k, outcome=x['outcome'], why=x['why'], kept=rnd['kept'], seats=x['seats'])
                if rnd['kept'] and x['outcome'] == 'cured':
                    self.cured(r, x, nm, self.rel(new[r['shot']][0] / 'work/out/check/look.json'))
                else:
                    self.left(r, LEFT.get(x['outcome'], 'unverified'),
                              'round %d: %s%s' % (k, x['outcome'], '' if rnd['kept'] else '; the revision was not kept (%s)' % rnd['why']), handed=nm)
            self.save()
            lib.log('motion look: round', k, 'kept' if rnd['kept'] else 'NOT kept', '(%s)' % rnd['why'], asked_of(rnd['else']))
            if rnd['kept']:
                row = dict(name=nm, handed_in=handed_in, revision_of=win['name'], **v)
                rows.append(row)
                runs[nm] = run
                win, src, pin, got, files = row, run / 'work' / 'out', dict(v['pin']), new, new_files
                for r in found:                                 # what stays open is measured on the version that is in use from here on
                    t = thing_of(got[r['shot']][1], r['thing']) if r['thing'] and r['thing'] != 'camera' else None
                    if not r.get('cured') and t:
                        r['numbers'] = numbers(t)
        block.update(chosen=win['name'] if win else None, kept=[r['round'] for r in block['rounds'] if r['kept']])
        out = win, dict(review, look=block)
        self.ends(block['chosen'])
        return out

    # ------------------------------------------------------------ station plan: in stage_lead, after the previs
    def at_plan(self, name, rec, d, pd, note, check):
        """The lead's plan is looked at through its cameras before anybody builds on it. Returns (the previs folder,
        the lead's record, the name of the session) whose plan is in hand from here on: the same three, or those of
        a revision that replaced it."""
        note0 = copy.deepcopy(note)
        try:
            return self.plan(name, rec, d, pd, note, check)
        except (lib.QuestionChanged, lib.MemoryShort, self.ns['Refused']):     # MemoryShort: on a `local` run a render of the look did not fit its GPU (lib.wait). Like a refusal, the scene stops and waits: the look is not "left out"
            raise
        except Exception as e:                                  # unverified = revert: a revision nobody checked is never the plan a scene is built on
            lib.log('motion look at station plan left out:', repr(e)[:300])
            before = self.dir / 'r1' / 'hand_before' if hasattr(self, 'dir') else None
            if before is not None and before.is_dir():          # a revision was, or was about to be, handed over: hand/ as it stood before the look began
                self.restore(check, d, self.ns['HAND'], before)  # (a failure of this is not caught: nothing is built on a plan that could not be put back)
            note.clear()
            note.update(note0)
            self.void(e, name)
            return pd, rec, name

    def restore(self, check, d, hand, before):
        """A revision that is not taken leaves nothing: the first plan is handed over once more by the same check (what a
        hand-over notes outside hand/ is then the first plan's again), and hand/ is the copy that was kept, byte for byte."""
        try:
            self.ns['take'].said(check, d / 'work' / 'out', {})
        except Exception as e:
            lib.log('motion look: the first plan could not be handed over again (%s); hand/ is put back from the copy' % repr(e)[:200])
        if tree(hand) != tree(before):
            for p in sorted(hand.rglob('*'), reverse=True):
                if p.is_file() or p.is_symlink():
                    p.unlink()
                elif p.is_dir():
                    p.rmdir()
            shutil.copytree(before, hand, symlinks=True, dirs_exist_ok=True)
            lib.guard()

    def plan(self, name, rec, d, pd, note, check):
        import simlane
        cfg, hand = self.cfg, self.ns['HAND']
        con = lib.read_json(hand / 'contracts.json')
        if not (con or {}).get('data'):
            return pd, rec, name
        self.begin()
        shots = led(con)
        got, found = self.first('plan', self.ns['files_of'](hand), simlane.pinmap(hand), shots)
        if got is None:
            return pd, rec, name
        self.tell(found, got)
        for k in range(1, rounds(cfg) + 1):
            orders = [r for r in found if r['reach'] in OPEN_AT['plan'] and not r.get('cured')]
            if not orders:
                break
            nm = 'lead_look%d' % k
            rnd = dict(round=k, orders=[r['key'] for r in orders], session=nm, kept=False)
            self.rec['rounds'].append(rnd)
            before = self.dir / ('r%d' % k) / 'hand_before'
            if not before.is_dir():                             # the plan as it is, to put back when the revision is not taken
                tmp = before.with_name('.hand_before.%d' % time.time_ns())
                shutil.copytree(hand, tmp, symlinks=True)
                tmp.rename(before)
            lead_out = d / 'work' / 'out'
            with self.ns['build_files']() as bf:
                own = self.ns['files_of'](lead_out)
                have = {rel for _, rel in own}
                given = own + [x for x in bf + self.ns['shared_files']() if x[1] not in have] + self.material(k, orders, got)
                ns = self.ns
                text = (ns['scene'](planning=True) + ns['role']('LEAD.md', LEAD_MIN='%g' % minutes(cfg))
                        + lib.fill((self.ns['ROLES'] / 'LEAD_LOOK.md').read_text(), LOOK_MIN='%g' % minutes(cfg)))
                d2 = self.ns['session'](nm, text, 'lead look%d' % k, files=given)
            self.ns['prod'](nm, d2, minutes(cfg))
            rec2 = self.ns['wait']([nm])[nm]
            note2, new, pd2 = {}, None, None
            missing = self.ns['take'].said(check, d2 / 'work' / 'out', note2) if evidence.admit(d2) else 'failed revision task'
            if missing is None:
                pd2 = self.ns['code_task']('previs_' + nm, self.ns['files_of'](hand), 'cd ~/work && blender -b --factory-startup -t 8 --python-exit-code 1 -P out/build.py -- --preview --samples 32 > out/build.log 2>&1', minutes=6)
                self.ns['wait'](['previs_' + nm])
                if not self.ns['set_report'](pd2, views=False, width=960)['rep']:
                    missing = 'the revised base does not build or a camera is missing'
            if missing is None:
                con2 = lib.read_json(hand / 'contracts.json')
                if sorted(led(con2)) != sorted(shots) or any(led(con2)[sid]['frames'] != shots[sid]['frames'] for sid in shots):
                    missing = 'the revision changed which shots the data leads or their lengths'
                else:
                    new = self.views(nm, self.ns['files_of'](hand), simlane.pinmap(hand), led(con2),
                                before={sid: g[0] / 'work/out/check/look.json' for sid, g in got.items()})
                    missing = None if new else 'no view of the revision'
            if missing is None:
                results, rest, rnd['else'] = self.check(k, orders, got, new, shots, nm)
                rnd['outcomes'] = {key: dict(outcome=x['outcome'], why=x['why'], margin=x['margin']) for key, x in results.items()}
                rnd['rest'] = rest
                worse = [key for key, x in results.items() if x['outcome'] == 'worse'] + (['something else of the motion (%s)' % '; '.join(rest)] if rest else [])
                cured = [key for key, x in results.items() if x['outcome'] == 'cured']
                rnd['kept'] = bool(cured) and not worse
                rnd['why'] = ('cured: %s' % ', '.join(cured) if rnd['kept'] else 'worse after the revision: %s' % '; '.join(worse) if worse
                              else 'no order was found cured: %s' % ', '.join('%s %s' % (key, x['outcome']) for key, x in sorted(results.items())))
            else:
                rnd['why'] = str(missing)[:600]
                results = {}
            for r in orders:
                x = results.get(r['key'])
                if x:
                    r['round'] = dict(round=k, outcome=x['outcome'], why=x['why'], kept=rnd['kept'], seats=x['seats'])
                if rnd['kept'] and x and x['outcome'] == 'cured':
                    self.cured(r, x, nm, self.rel(new[r['shot']][0] / 'work/out/check/look.json'))
                else:
                    self.left(r, LEFT.get((x or {}).get('outcome'), 'unverified'),
                              'round %d: %s%s' % (k, x['outcome'] if x else 'not looked at', '' if rnd['kept'] else '; the revision was not kept (%s)' % rnd['why']), handed=nm)
            self.save()
            lib.log('motion look: the plan\'s revision', k, 'is kept' if rnd['kept'] else 'is NOT kept', '(%s)' % rnd['why'], asked_of(rnd.get('else')))
            if rnd['kept']:
                note.clear()
                note.update(note2, motion_look=dict(revision_of=name, round=k))
                pd, rec, name, d, got = pd2, rec2, nm, d2, new
                shots = led(lib.read_json(hand / 'contracts.json'))
            else:
                self.restore(check, d, hand, before)
        self.ends(name)
        return pd, rec, name



def outcome(answers):
    """What several seats' answers about one problem come to (checks/closing.py outcome(), the same rule): cured only
    when every seat that was asked answered and says cured; worse or still there when one says so; else unverified."""
    if not answers or any(a not in ('cured', 'still there', 'worse') for a in answers):
        return 'worse' if 'worse' in answers else 'still there' if 'still there' in answers else 'unverified'
    return 'worse' if 'worse' in answers else 'still there' if 'still there' in answers else 'cured'


def verdict(votes, r, thing, author, names):
    """One finding after a revision: the seats' outcome held against the program's numbers, with its margin."""
    got = outcome(votes)
    why = None
    if got == 'cured' and len(votes) < 2:
        got, why = 'unverified', 'one seat alone does not close a finding'
    elif got == 'cured' and r.get('check'):
        ok = passes(r['check'], thing)
        if not ok:
            got, why = ('still there' if ok is False else 'unverified'), 'the program\'s number does not meet what the contract asks, whatever the seats say'
    elif got == 'cured' and r.get('unchanged'):
        got, why = 'unverified', 'the seats say cured, and the numbers of the thing are the ones of before: its motion did not change'
    n_for, n_against = sum(v == 'cured' for v in votes), sum(v in ('still there', 'worse') for v in votes)
    return dict(outcome=got, why=why, by=list(names), author=author,
                margin=dict(asked=len(votes), **{'for': n_for}, against=n_against, flip=1 if got == 'cured' else max(1, len(votes) - n_for)))


def closing(r, res, tag, new_look):
    """The record of a cure, in the form of the ledger's closing record (checks/closing.py): the question, what it was
    asked of (the revision and its look on the blockout), who answered, never the author, the answer and its margin."""
    return dict(question=r['question'], asked_of=dict(version=tag, proof=new_look, frames=r['frames']), by=res['by'], author=res['author'],
                answer='cured', margin=res['margin'])


# ---------------------------------------------------------------- the two hooks' entries
def before_keep(sim, win, review, rows, runs):
    """lanework/simlane.py Sim.decide(): the look at station data, with the names the lane was given by the scheduler."""
    return Look(sim.ns, 'data').at_data(sim, win, review, rows, runs)


def suffix(chosen):
    """The task that ran the chosen program, for simlane.program_ref(): a revision of the look is `sim_look<k>`,
    run by `simrun_look<k>`. None for every other name."""
    chosen = str(chosen or '')
    return chosen[4:] if chosen.startswith('sim_look') and chosen[8:].isdigit() else None


def tree(folder):
    """{relative name: bytes} of every file of a folder."""
    folder = Path(folder)
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob('*')) if p.is_file() and not p.is_symlink()}
