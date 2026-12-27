# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The joined scene (all_joined.py: one long take of 240 frames led by data, with the late sound that follows the
motion, the proof, `closure: "act"`, the quality check acting, a small camera, the operator kit and a variant) with
`reopen_rounds: 1`: the keys of the real runs together with the reopen stage (lanework/reopen.py), on a CPU with
stand-in sessions (_scene.py, _all_plug.py: its fix session leaves one problem of the review to the data).

The round must be ordered for that problem and kept; the take is locked again on the new version of the data; the
round's own seats close nothing: the finding waits (`pending` in the stage's record) and is closed on the answer
of seats that are not the round's, about the new lock; and everything after the round stands on that version: the close look of closure "act" compared the new lock with the
one before, the farm is planned from the new lock, the sound that follows the motion was made from the version in
use, the proof was planned and run on it and was given the new lock and the pin of the choice, the variant was built
from the new lock, and the film's delivery record lacks neither the finding nor the proof.
The run is kept in ~/work/joined/reopen/run and a short form of every record is printed, whatever the outcome."""
import json
import sys

import os
import subprocess

import _joined
from _joined import Checks, config, make, summary, ended, rj, short, tree, here

sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import evidence  # noqa: E402
import simlane  # noqa: E402

ITEM = 'review:S1:motion1'
KEYS = dict(reopen_rounds=1)
if (tree / 'checks' / 'closing.py').is_file():
    # A tree that has the check of a fix author's label starts no round unless that check acts (reopen.validate),
    # and the joined scene has no stand-in for its seat: the scene is started with one that upholds the label
    # for the data (_reopen_joined_plug.py), and is otherwise the scene of _joined.py.
    KEYS['closure_label'] = 'act'

    def start(run, cfg=None, resume=False):
        env = dict(os.environ, CASE='healthy', PLUG=str(here / '_reopen_joined_plug.py'),
                   LABEL=json.dumps(dict(verdict='upheld', needs=['data#ch:bob'], reach='data', why='only another motion of the weight cures it')))
        for k in ('KILL', 'CONFIG', 'SIZE', 'PLAY', 'DATA_CASE', 'SOUND_PLUG', 'PILOT_FAKE_SOUND', 'QCACT_LATE', 'QCACT_HELD', 'PROOF_DATA', 'PROOF_FIELD'):
            env.pop(k, None)
        if cfg is not None:
            env['CONFIG'] = json.dumps(cfg)
        p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)] + (['--resume'] if resume else []), env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=780)
        return p.returncode, p.stdout
    _joined.start = start
ck = Checks()
run, starts = make('reopen', config(**KEYS))
print('\n'.join(summary(run, starts)), flush=True)
r = lambda p, d=None: rj(run / p, d)
ck.true('the scene ended well, with its film', ended(run, starts), summary(run, starts)[-1])
re_, fix, build = r('stage/5-reopen.json', {}) or {}, r('stage/5-fix.json', {}) or {}, r('stage/2-build.json', {}) or {}
print('5-reopen:', short({k: v for k, v in re_.items() if k not in ('final', 'trials')}, 900), flush=True)
trials = re_.get('trials') or [{}]
print('round 1:', short({k: v for k, v in trials[0].items() if k not in ('from', 'to', 'admission', 'invalid')}, 1500), flush=True)
was = (fix.get('shots') or {}).get('S1', {}).get('version')
ck.true('reopen: one round was ordered for the problem the fix session left to the data, and kept; the finding its own seats saw cured waits for seats that are not the round\'s',
        re_.get('items') == [ITEM] and len(trials) == 1 and trials[0].get('kept') is True and re_.get('pending') == [ITEM] and re_.get('cured') == [],
        short(dict(items=re_.get('items'), pending=re_.get('pending'), cured=re_.get('cured'), why=trials[0].get('why')), 700))
ck.true('reopen: the take was locked again under a new name; the record of the fix stage is as it was', (re_.get('shots') or {}).get('S1', {}).get('name') == '%sre1' % was
        and (re_.get('shots') or {}).get('S1', {}).get('of') == was, short(re_.get('shots'), 400))
choice, first = r('data/choice.json', {}) or {}, (build.get('data') or {})
new = simlane.pinmap(run / 'data/chosen') if (run / 'data/chosen').is_dir() else {}
ck.true('data: version 2 is in use, version 1 is kept whole, the choice has its history', choice.get('version') == 2 and choice.get('pin') == new != first.get('pin')
        and simlane.pinmap(run / 'data/versions/v1') == first.get('pin') and [h.get('version') for h in choice.get('history') or []] == [1]
        and simlane.pinmap(run / 'hand') == new == simlane.pinmap(run / 'set'), short({k: choice.get(k) for k in ('version', 'chosen', 'history')}, 500))
tasks = {p.stem: rj(p) for p in (run / 'tasks').glob('*.json')}
ck.true('closure "act": the close look was made on the new lock, beside the one before', bool([n for n in tasks if n.startswith('close_%sre1_' % was)]) and not trials[0].get('worse'),
        sorted(n for n in tasks if n.startswith(('close_', 'pilot_probe_')))[:30])
# the lock the round replaced, at the end of the scene (the close look at the new lock beside it, the farm and the film have run)
old = run / 's' / ('lock_%s' % was) / 'work' / 'out'
kept_as = (rj(old / 'check' / 'check.json', {}) or {}).get('blend_sha256')
wrote = sorted(str(q.relative_to(old)) for q in old.rglob('*') if q.is_file() and q.stat().st_mtime >= (re_.get('_start') or 0)) if old.is_dir() else ['no such folder']
ck.true('the lock that was replaced is as it was made: its saved file has the hash its own check recorded when it was locked',
        (old / 'scene_s1.blend').is_file() and bool(kept_as) and evidence.digest(old / 'scene_s1.blend') == kept_as, [str(old), kept_as])
ck.true('... and no file of its out folder was written after the round began: whoever verifies the later version can open the earlier one beside it', not wrote, wrote[:12])
plan = r('farm/plan.json', {}) or {}
ck.true('farm: planned from the new lock', [g.get('version') for g in plan.get('groups') or []] == ['%sre1' % was], [(g.get('version'), g.get('blend')) for g in plan.get('groups') or []])
items = {i['id']: i for i in (r('findings.json', {}) or {}).get('items') or []}
it = items.get(ITEM) or {}
cure, cl = it.get('round_cure') or {}, it.get('closing') or {}
ck.true('closing: the finding is repaired on an answer about the new lock by seats that are not the round\'s (the lock and its file, the version, the frames, the seats, the margin); '
        'what the round\'s own seats said stands beside it', it.get('state') == 'repair' and it.get('by') == 'reopen'
        and (it.get('evidence') or {}).get('lock') == '%sre1' % was and (it.get('evidence') or {}).get('data_version') == 2 and bool(cl.get('by'))
        and cl.get('answer') == 'cured' and (it.get('reopen') or {}).get('credit') in ('verify', 'seats') and bool(cure.get('by')) and not set(cl.get('by') or ()) & set(cure.get('by') or ())
        and (cl.get('asked_of') or {}).get('version') == '%sre1' % was and (cl.get('asked_of') or {}).get('pin') == (rj(run / 's' / ('lock_%sre1' % was) / 'work/out/check/check.json', {}) or {}).get('blend_sha256')
        and (it.get('reopen_credit') or {}).get('outcome') == 'cured', short({k: it.get(k) for k in ('state', 'by', 'why', 'reopen', 'reopen_credit', 'closing', 'round_cure')}, 1500))
ck.true('closure: nothing in the ledger is open at the end', bool(items) and not [i for i in items.values() if i.get('state') == 'open'], [i['id'] for i in items.values() if i.get('state') == 'open'])
film, log = r('stage/7-film.json', {}) or {}, (run / 'sched.log').read_text() if (run / 'sched.log').exists() else ''
ck.true('sound: the late sound follows the version in use and is under the film', (film.get('sound_follow') or {}).get('state') == 'published' and bool((film.get('sound') or {}).get('ok'))
        and 'is not the version this scene chose' not in log, short(dict(follow=film.get('sound_follow'), lines=[ln[:200] for ln in log.splitlines() if 'version this scene chose' in ln][:3]), 700))
state = r('proof/state.json', {}) or {}
texts = {str(p.relative_to(run)): p.read_text(errors='replace') for p in sorted((run / 'proof').rglob('*.json'))} if (run / 'proof').is_dir() else {}
on_new = sorted(n for n, text in texts.items() if new.get('data/channels.npz', 'none') in text)
on_old = sorted(n for n, text in texts.items() if (first.get('pin') or {}).get('data/channels.npz', 'none') in text and new.get('data/channels.npz', 'none') not in text)
ck.true('proof: planned and run on the version in use, never on the earlier one', (run / 'proof' / 'PROOF.md').exists() and bool(on_new) and not on_old,
        short(dict(new=on_new, old=on_old, state=state), 700))
spec = r('proof/SPEC.json', {}) or {}
given = {name: src for src, name in spec.get('mounts') or []}
ck.true('proof: it was given the lock that goes on and the pin of the choice in use', '/s/lock_%sre1/' % was in str(given.get('lock_S1'))
        and (spec.get('pinned') or {}).get('map') == new and not [x for x in given.values() if '/s/lock_%s/' % was in str(x)],
        short(dict(lock=given.get('lock_S1'), record=(spec.get('pinned') or {}).get('record')), 500))
lacks = (r('film/delivery.json', {}) or {}).get('lacks') or {}
ck.true('deliver: the film lacks neither the finding nor the proof', ITEM not in json.dumps(lacks) and 'proof' not in lacks and 'upstream' not in lacks, short(lacks, 900))
var = run / 'variants' / 'blue'
ck.true('variant: the variant was built from the new lock and did not fail', var.is_dir() and not (var / 'failed.flag').exists()
        and '%sre1' % was in json.dumps((rj(var / 'plan.json', {}) or {}).get('shots') or []), [(var / 'failed.flag').read_text()[:600] if (var / 'failed.flag').exists() else sorted(p.name for p in var.iterdir()) if var.is_dir() else 'no variant'])
ck.true('no advisory step was left out because it raised', 'left out:' not in log, [ln[:300] for ln in log.splitlines() if 'left out:' in ln][:4])
ck.end('reopen_joined: the joined scene with reopen_rounds 1: one round ordered and kept; the lock, the farm, the sound, the proof, the variant and the closing stand on version 2 of the data')
