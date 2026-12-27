# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The dependency record in a whole scene: the joined stand-in scene (_joined.py: one long take led by data, with
sound, proof, closure, the quality check and a variant, made by the scheduler of the tree with stand-in sessions)
once with config `deps` and once without.

With the key: every session folder says where its files were taken from, every stage end appends its results to
RUN/deps/log.jsonl, the film check is written and holds, and the four links a run without the record cannot give are
there (a judgement names the version and the pictures it was shown, the master the frames it was cut from, the proof
the film and frames it tested, the set the tasks its files came from). The share of links that is still only assumed
from the order of events is printed: that number is what the record is worth.

Then the data of the finished run is replaced by another version, as a reopened lock that was kept would leave it,
and nothing else is touched: the film check must fail, on nothing but results that invalid() named for that change.
The named results are then given a new version one by one in invalid()'s order (a stand-in for making them again);
the check must go on failing until the last one that the film stands on is done and every author in view is kept
through the one door (carry(): a result a program made from its work holds its check record for the version in use)
or, where the door keeps it on neither ground, has written again; and it must fail again when one of them is
deliberately left as it was. The record of the film check is made when the change is kept (after_change()), and
what the record cannot tell is said with its count (verdict `holds?`), never passed in silence.

Without the key: no record, no sources.json, the same tasks and the same stages."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from _joined import Checks, config, ended, make, summary

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import deps  # noqa: E402

ck = Checks()
run, starts = make('deps', config(deps=True))
print('\n'.join(summary(run, starts)[:3]), flush=True)
ck.true('with the key: the scene ended well, with its film', ended(run, starts), summary(run, starts)[-1])
off, starts_off = make('nodeps', config())
ck.true('without the key: the scene ended well, with its film', ended(off, starts_off), summary(off, starts_off)[-1])

# ---------------------------------------------------------------- without the key nothing is written, and the scene is the same scene
names = lambda r: sorted(re.sub(r'_[0-9a-f]{8,}$', '', p.stem) for p in (r / 'tasks').glob('*.json'))      # (a name may end in a digest of its inputs)
stages = lambda r: sorted(p.stem for p in (r / 'stage').glob('*.json'))
ck.true('without the key: no RUN/deps and no sources.json in any session folder', not (off / 'deps').exists() and not list(off.glob('s/*/sources.json')),
        [str(p) for p in list(off.glob('s/*/sources.json'))[:3]])
ck.true('the key changes neither the tasks of the scene nor its stages (%d tasks, %d stages)' % (len(names(run)), len(stages(run))),
        names(run) == names(off) and stages(run) == stages(off), dict(only_on=sorted(set(names(run)) - set(names(off)))[:8], only_off=sorted(set(names(off)) - set(names(run)))[:8]))
given = lambda r: {re.sub(r'_[0-9a-f]{8,}$', '', p.parent.name): sorted(json.loads(p.read_text())) for p in r.glob('s/*/attachments.json')}
ck.true('every task was given files under the same names in both scenes', given(run) == given(off),
        sorted(k for k in given(run) if given(run).get(k) != given(off).get(k))[:8])

# ---------------------------------------------------------------- with the key: the record
log = deps.load(run)
src = list(run.glob('s/*/sources.json'))
ck.true('the log is there (%d lines, %d results) and %d session folders say where their files were taken from' % (
    len(log.records()), len(log.ids()), len(src)), len(log.ids()) > 20 and len(src) > 5)
film = json.loads((run / 'deps' / 'film.json').read_text()) if (run / 'deps' / 'film.json').exists() else {}
text = (run / 'sched.log').read_text()
took = [float(m.group(1)) for m in re.finditer(r'deps: \d+ result\(s\) recorded at the end of \S+ in ([\d.]+) s', text)]
files = lambda r: sum(1 for p in r.rglob('*') if p.is_file() and not p.is_symlink())
print('PRICE of the key in this scene: %d files written (%d sources.json with %d bytes, RUN/deps: %s with %d bytes) of %d files in the run '
      '(%d without the key); %d stage ends took %.1f s in all (the longest %.1f s)' % (
          len(src) + len(list((run / 'deps').iterdir())), len(src), sum(p.stat().st_size for p in src), ', '.join(sorted(p.name for p in (run / 'deps').iterdir())),
          sum(p.stat().st_size for p in (run / 'deps').iterdir()), files(run), files(off), len(took), sum(took), max(took or [0])), flush=True)
dl = lambda: json.loads((run / 'film' / 'delivery.json').read_text()) if (run / 'film' / 'delivery.json').exists() else {}
print('the film check at the end of the scene: %s' % film.get('verdict_says'), flush=True)
ck.true('the film check was written when the film was cut, is a pass (%s), sched.log says so in one line and the delivery has no lack of it' % film.get('verdict'),
        film.get('verdict') in deps.PASSES and (film.get('ok') is True) == (film.get('verdict') == 'holds') and film.get('ok') in (True, None)
        and 'deps: NOTHING STALE IN THE FILM (at the end of stage ' in text and 'were not recorded' not in text and 'WAS NOT MADE' not in text
        and not [k for k in (dl().get('lacks') or {}) if k.startswith('stale')],
        [film.get('says'), [ln for ln in text.splitlines() if 'deps:' in ln][-3:], sorted(dl().get('lacks') or {})])
far = film.get('assumed') or {}
ck.true('what the record cannot tell is no pass in silence: `holds` is said only with no result reached through an assumed link alone; here %d are (%s), the verdict '
        'is `%s`, and the delivery carries the count in its entry `stale` beside the lacks' % (far.get('n') or 0, ', '.join((far.get('stage') or []) + (far.get('maker') or [])) or '-',
                                                                                            film.get('verdict')),
        (film.get('verdict') == 'holds?') == bool(far.get('n')) and ((dl().get('stale') or {}).get('assumed') or {}).get('n') == (far.get('n') or None)
        and (not far.get('n') or 'holds for what the record tells' in (dl().get('stale') or {}).get('says', '')), [far, dl().get('stale')])
g = deps.graph(run)
cur = [g.current(i) for i in g.ids()]
links = [(r, e) for r in cur for e in r['from']]
share = {b: sum(1 for _, e in links if e.get('basis') == b) for b in deps.BASES}
print('LINKS with the key: %d results, %d links: %s; assumed from the order of events: %.1f%%' % (
    len(cur), len(links), ', '.join('%s %d' % kv for kv in share.items() if kv[1]), 100.0 * share['time'] / max(1, len(links))), flush=True)
goff = deps.graph(off)
loff = [e for i in goff.ids() for e in goff.current(i)['from']]
soff = {b: sum(1 for e in loff if e.get('basis') == b) for b in deps.BASES}
print('LINKS without the key (derived): %d results, %d links: %s; assumed from the order of events: %.1f%%' % (
    len(goff.ids()), len(loff), ', '.join('%s %d' % kv for kv in soff.items() if kv[1]), 100.0 * soff['time'] / max(1, len(loff))), flush=True)
for cls in deps.CLASSES:
    rs = [r for r in cur if r['class'] == cls]
    firm = [r for r in rs if any(e.get('basis') != 'time' for e in r['from'])]
    whole = [r for r in rs if r['from'] and not any(e.get('basis') == 'time' for e in r['from'])]
    print('  %-9s %3d results: %3d with every link recorded, %3d with at least one recorded link, %3d with assumed links only or none' % (
        cls, len(rs), len(whole), len(firm), len(rs) - len(firm)), flush=True)
made = [r for r in cur if r['class'] != 'chosen']
print('RESULTS with the key, the stage records left out: %d, of them %d with every link recorded (%.1f%%), %d with a link that is only assumed' % (
    len(made), len([r for r in made if not any(e.get('basis') == 'time' for e in r['from'])]),
    100.0 * len([r for r in made if not any(e.get('basis') == 'time' for e in r['from'])]) / max(1, len(made)),
    len([r for r in made if any(e.get('basis') == 'time' for e in r['from'])])), flush=True)
print('    with a link that is only assumed: %s' % ', '.join(sorted('%s (%s)' % (r['id'], ', '.join(sorted({e['id'] for e in r['from'] if e.get('basis') == 'time'})))
                                                               for r in made if any(e.get('basis') == 'time' for e in r['from']))), flush=True)
inst = [v for q in src for v in json.loads(q.read_text()).values()]
print('  given files: %d from the run, %d from the install, %d from elsewhere' % (
    len([v for v in inst if not v.startswith(('install:', '/'))]), len([v for v in inst if v.startswith('install:')]), len([v for v in inst if v.startswith('/')])), flush=True)
ck.true('with the key fewer links are only assumed than without it', share['time'] / max(1, len(links)) < soff['time'] / max(1, len(loff)), [share, soff])

masters = [r for r in cur if r['kind'] == 'master']
frames = {r['id']: r for r in cur if r['kind'] == 'frames'}
ck.true('link 1, master -> frames: every master names the frames it was cut from, by the identity over every frame\'s digest',
        bool(masters) and bool(frames) and all({e['id']: e['is'] for e in m['from'] if e['id'] in frames} == {i: f['is'] for i, f in frames.items()} for m in masters),
        [m['from'] for m in masters][:1])
seats = [r for r in cur if r['class'] == 'judgement']
shown = {r['id']: [x for x in deps.looked_at(g, r['id']) if x['result'].startswith(('lock:', 'task:', 'frames:')) and x['files']] for r in seats}
known = [i for i, rows in shown.items() if rows]
print('  judgements: %d, of them %d name what they were shown with its digests (%s ...)' % (len(seats), len(known), ', '.join(known[:6])), flush=True)
lock_seats = [i for i, rows in shown.items() if any(x['basis'] in ('hash', 'path') and all(len(str(v)) == 64 for v in x['files'].values()) for x in rows)]
only = [r['id'] for r in seats if not any(e.get('basis') in ('hash', 'record', 'path') for e in r['from'])]
print('  judgements that name a version with the pictures and their digests: %d; by the lock itself: %d; by name or time only: %d (%s ...)' % (
    len(lock_seats), len([i for i, rows in shown.items() if any(x['result'].startswith('lock:') for x in rows)]), len(only), ', '.join(only[:6])), flush=True)
ck.true('link 2, judgement -> picture: seats name the version of what they were shown, the pictures and their digests (%d of %d seats)' % (len(lock_seats), len(seats)),
        bool(lock_seats), {i: shown[i] for i in known[:2]})
proof = g.current('proof')
ck.true('link 4, proof -> film: the proof names the master and the frames it tested, as they are in the film',
        proof is not None and any(e['id'].startswith('master:') and e['is'] == g.current(e['id'])['is'] for e in proof['from'])
        and any(e['id'] in frames and e['is'] == frames[e['id']]['is'] for e in proof['from']) and 'proof' in deps.delivered(g), proof and proof['from'])
st = g.current('set')
by_hash = sorted(p for p, ids in (st.get('made') or {}).items() if any(e['id'] in ids and e.get('basis') == 'hash' for e in st['from'])) if st else []
ck.true('link 3, what the scheduler puts together: the set names, file by file, the task its bytes came from (%d of %d files)' % (len(by_hash), len((st or {}).get('parts') or {})),
        bool(by_hash), st and st['from'][:3])
dark_set, tied = sorted((st or {}).get('dark') or []), sorted((st or {}).get('same_second') or [])
print('the set: files nobody is known to have made: %s; files whose maker the bytes name and the clock could not order (the maker was born within the '
      'second of the file\'s time, on a file system that keeps whole seconds): %s' % (', '.join(dark_set) or 'none', ', '.join(tied) or 'none'), flush=True)
ck.true('... and a task that is born in the second in which its file lands in the set keeps its file: no file of the set is left to the order of events',
        not dark_set, dict(dark=dark_set, by_time=sorted(e['id'] for e in (st or {}).get('from', []) if e.get('basis') == 'time')))

# ---------------------------------------------------------------- the answers on it
rows = deps.invalid(g, 'data')
sure = [r['result'] for r in rows if r['state'] == 'stale' and r['sure']]
maybe = [r['result'] for r in rows if r['state'] == 'stale' and not r['sure']]
view = [r['result'] for r in rows if r['state'] == 'in view']
pos = {r['result']: r['rank'] for r in rows}
print('a change of the data: %d surely stale, %d may be stale, %d authors in view; price: %s' % (len(sure), len(maybe), len(view),
                                                                                              json.dumps(deps.price(g, rows)['stale'])), flush=True)
elected = sorted({x['id'] for f in frames.values() for e in f['from'] for x in ([e] if e['id'].startswith('lock:') else g.current(e['id'])['from'] if e['id'].startswith('shot:') else [])
                  if x['id'].startswith('lock:')})          # the lock the frames were rendered from: named by the frames, or by the shot's election that they name
need = [m['id'] for m in masters] + list(frames) + ['sound', 'proof'] + elected
ck.true('a change of the data makes the lock in the film (%s), its frames, the sound, the masters and the proof surely stale' % ', '.join(elected),
        bool(elected) and set(need) <= set(sure), [elected, sorted(set(need) - set(sure))])
use = {r['result']: r['use'] for r in rows}
by_use = {u: sorted(i for i in sure if use[i] == u) for u in deps.USES}
print('... of the surely stale ones: %s; of the authors in view: %s' % (', '.join('%s %d' % (u, len(v)) for u, v in by_use.items()),
                                                                         ', '.join('%s %d' % (u, sum(1 for i in view if use[i] == u)) for u in deps.USES)), flush=True)
print('    only shown: %s' % ', '.join(by_use['shown'][:30]), flush=True)
spare = sorted(i for i in sure if i.startswith('lock:') and i not in need)                         # the locks of versions that were not elected
print('    the locks of versions that were not elected: %s' % ', '.join('%s (%s)' % (i, use[i]) for i in spare), flush=True)
ck.true('... and says what each is to the film: the film is made of those; a lock of a version that was not elected is never counted as a piece of the film; '
        'every stale result has one use',
        all(use.get(i) == 'film' for i in need) and not [i for i in spare if use[i] == 'film'] and all(use[r['result']] in deps.USES for r in rows),
        [[(i, use.get(i)) for i in need if use.get(i) != 'film'], [(i, use[i]) for i in spare]])
late = [(r, e['id']) for r in pos for e in g.current(r)['from'] if e['id'] in pos and e['id'] != r and e['is'] == g.current(e['id'])['is'] and pos[e['id']] > pos[r]]
ck.true('... in an order that puts each after the current version of what it was made from', not late, late[:6])
tv = deps.to_verify(run, g, rows)
ck.true('... and the authors who had the data in view are listed to be verified, each with what a program can say (%s)' % ', '.join(
    '%s: %s' % (v['by'], v['how']) for v in tv[:6]), len(tv) == len(view) and bool(view) and all(v['how'] in ('by program', 'compare', 'by eye') for v in tv))
ck.true('the film check holds on the finished run', deps.ok(deps.film_stale(g)) and not [r for r in deps.film_stale(g) if r['state'] in ('superseded', 'mixed')], deps.film_stale(g)[:3])
fs = deps.film_stale(g)
tiers, told, far_now = deps.material(g), deps.settled(fs), deps.assumed(fs)
print('what the lists of the stages name beside what goes on: %d replaced (%s), %d only shown (%s), %d the record cannot tell (%s)' % (
    len(told['replaced']), ', '.join('%s by %s' % kv for kv in sorted(told['replaced'].items())) or '-', len(told['shown']),
    ', '.join('%s: %s goes on' % (k, ' + '.join(v)) for k, v in sorted(told['shown'].items())) or '-', far_now['n'], ', '.join(far_now['stage'] + far_now['maker']) or '-'), flush=True)
ck.true('PER THING: a result on a replaced version that only the list of a stage names is not counted only where the record names what goes on in its place: every '
        '`replaced` row names a successor the film is made of, every `shown` row what goes on for the same thing, and none of them is a result the film is made of '
        'or may be made of (material(): by programs alone, or behind a file nobody is known to have made); what is left is counted and makes the verdict `holds?`',
        all(tiers.get(v) == 0 for v in told['replaced'].values()) and all(told['shown'].values())
        and not [i for i in list(told['replaced']) + list(told['shown']) if tiers.get(i) in (0, 2)]
        and set(far_now['stage'] + far_now['maker']).isdisjoint(set(told['replaced']) | set(told['shown']))
        and (deps.verdict(fs) == 'holds?') == bool(far_now['n']), [told, far_now, deps.verdict(fs)])
p = subprocess.run([sys.executable, '-B', str(tree / 'common' / 'deps.py'), str(run), '--change', 'data', '--film', '--json'], capture_output=True, text=True, timeout=300)
rep = json.loads(p.stdout) if p.returncode == 0 and p.stdout.strip().startswith('{') else {}
ck.true('the reader gives the same answers (exit 0, logged, the film holds, the same stale set)', p.returncode == 0 and rep.get('logged') is True and rep['film']['verdict'] in deps.PASSES
        and rep['film']['ok'] in (True, None) and [r['result'] for r in rep['change']['rows']] == [r['result'] for r in rows], (p.stdout + p.stderr)[-600:])

# ---------------------------------------------------------------- the data is replaced and nothing else: every result built on it is a left-over
before = (run / deps.LOG).read_text()
choice = json.loads((run / 'data' / 'choice.json').read_text())
old = dict(choice['pin'])
choice['history'] = [dict(version=1, pin=old, chosen=choice.get('chosen'), replaced_by='reopen/r1/round.json')]
choice['version'] = 2
choice['pin'] = {k: (v[::-1] if k.endswith(('channels.npz', 'events.jsonl', 'META.json')) else v) for k, v in old.items()}
(run / 'data' / 'choice.json').write_text(json.dumps(choice))
deps.refresh(run, stage='5-reopen')
changed = (run / deps.LOG).read_text()                          # the log as the change leaves it
g2 = deps.graph(run)                                            # (the log and the run agree here: both are read)
ck.true('the new version of the data is the current one in the record, the old one is kept', g2.current('data')['is'] != g.current('data')['is']
        and g2.version('data', g.current('data')['is']) is not None and (run / deps.LOG).read_text().startswith(before))
bad = deps.film_stale(g2)
found = {r['result'] for r in bad if r['state'] == 'superseded'}
print('after the change, nothing made again: the film check names %s' % sorted(found), flush=True)
ck.true('the film check fails, and names nothing that invalid() had not named for this change', not deps.ok(bad) and bool(found) and found <= set(sure) | set(view),
        sorted(found - set(sure) - set(view)))
p = subprocess.run([sys.executable, '-B', str(tree / 'common' / 'deps.py'), str(run), '--film', '--quiet'], capture_output=True, text=True, timeout=300)
ck.true('the reader exits 1 and says DOES NOT HOLD', p.returncode == 1 and 'DOES NOT HOLD' in p.stdout, (p.stdout + p.stderr)[-400:])
said = []
wrote = deps.after_change(run, 'the data was replaced (the stand-in of this test keeps the change)', dict(deps=True), said.append)
fj = json.loads((run / 'deps' / 'film.json').read_text())
ck.true('after_change(): the film check is made again at the moment a change is kept, not only at a stage end: film.json is for the change (`after`, no stage), '
        'says stale, the delivery has the lack `stale`, the log says DOES NOT HOLD, and the log of the record is as the change left it',
        wrote is not None and fj.get('verdict') == 'stale' and fj.get('stage') is None and 'the data was replaced' in (fj.get('after') or '')
        and 'stale' in (dl().get('lacks') or {}) and any('DOES NOT HOLD' in x and '(after the data was replaced' in x for x in said)
        and (run / deps.LOG).read_text() == changed and deps.after_change(run, 'x', {}, said.append) is None,
        [fj.get('verdict'), fj.get('after'), sorted(dl().get('lacks') or {}), said[-1:]])


def again(g, rid):
    """A stand-in for making a result again: a new version of it that names the current version of every input."""
    r = g.current(rid)
    frm = [dict(e, **{'is': g.current(e['id'])['is']}) if g.current(e['id']) else e for e in r['from']]
    more = {k: v for k, v in r.items() if k not in ('v', 'id', 'is', 'from', 'class', 'at', 'carried')}
    if (more.get('check') or {}).get('held') and g.current('data'):     # (a lock made again writes its check record for the data it was given)
        more['check'] = dict(more['check'], held=['data', g.current('data')['is']])
    return deps.note(run, deps.record(rid, deps.fingerprint([r['is'], 'again']), frm, r['class'], at=time.time(), **more))


todo = [r['result'] for r in rows if r['state'] == 'stale']
in_film = deps._behind(g2, deps.delivered(g2))
last = max((i for i in todo if i in in_film and i in sure), key=lambda i: pos[i])
held = True
for rid in todo:
    if rid == last:                                             # one step before the end: everything but the last one is made again
        mid = deps.film_stale(deps.load(run))
        held = not deps.ok(mid)
    again(deps.load(run), rid)                                  # (from here on the log alone is read: the stand-in changes no file of the run)
ck.true('made again one by one in invalid()\'s order: the check still fails before the last result the film stands on (%s)' % last, held)
g3 = deps.load(run)
bad = deps.film_stale(g3)
left = {r['result'] for r in bad if r['state'] == 'superseded'}
ck.true('with all of them made again only authors who had the data in view are left (%s)' % ', '.join(sorted(left)), left <= set(view), sorted(left - set(view)))
res = deps.settle(run, None, by='reopen/r1', cfg=dict(deps=True), read=deps.load)    # (the log alone: the stand-in changed no file of the run)
print('settle(): kept without being asked (a finding each), with what a program made again from their work: %s; left to decide: %s' % (
    ', '.join('%s (%s)' % (c['id'], ', '.join(c['carried']['checked_by'])) for c in res['carried']) or '-',
    ', '.join(sorted({r['result'] for r in res['left']})) or '-'), flush=True)
ck.true('settle() keeps authors only, each with a result that was made again named as what a program checked, and leaves nothing but authors',
   bool(res['carried']) and all(g3.current(c['id'])['class'] == 'authored' and c['carried']['checked_by'] for c in res['carried'])
   and {r['result'] for r in res['left']} <= set(view), [[c['id'] for c in res['carried']], sorted({r['result'] for r in res['left']})])
ck.true('... nobody asked these authors again, and every one of them saw the data that was replaced: each decision says unverified, each is a finding that '
        'names what the session was shown, and no decision calls anything verified',
        all(c['carried']['ground'] == 'unverified' and 'WITHOUT asking' in c['carried']['why'] for c in res['carried'])
        and {f['result'] for f in res['findings']} == {c['id'] for c in res['carried']} and all(f['given'] or f['shown'] for f in res['findings']),
        [(c['id'], c['carried'].get('ground')) for c in res['carried']])
asks = deps.to_ask(deps.load(run))
ck.true('to_ask(): the authors to ask again are the ones kept unverified and the ones left on the data, each once per input, with the version it saw',
        {a['result'] for a in asks} == {c['id'] for c in res['carried']} | {r['result'] for r in res['left'] if r.get('class') == 'authored'}
        and all(a['was'] and a['now'] and a['was'] != a['now'] for a in asks), [(a['result'], a['on'], a['state']) for a in asks])
ck.true('... and every decision names its check: the check record of the lock that was made again, the version of the data in use, the three data rules',
        all(c['carried'].get('check') and c['carried']['check']['record'] and c['carried']['check']['version'] == g3.current('data')['is']
            and set(deps.RULES) <= set(c['carried']['check']['rules']) for c in res['carried']), [c['carried'].get('check') for c in res['carried']][:2])
ck.true('... each author that is left on the data says why it is open', all(r.get('open') for r in res['left'] if r.get('class') == 'authored' and r.get('on') == 'data'),
        [(r['result'], r.get('on'), r.get('open')) for r in res['left']][:4])
SAYS = lambda v: dict(by=v.split(':', 1)[1] + '_ask1', says='stand-in: nothing in my work depends on what changed', record='s/%s_ask1/work/out/answer.json' % v.split(':', 1)[1])


def remake():
    """A stand-in for what follows a refusal of the door: the author writes its work again, and what was made from it
    is made again (whatever the film check still names on a replaced version, each after what it was made from)."""
    done = []
    for _ in range(600):
        gx = deps.load(run)
        late = deps.order(gx, {r['result'] for r in deps.film_stale(gx) if r['state'] in ('superseded', 'mixed')})
        if not late:
            return done
        again(gx, late[0])
        done.append(late[0])
    raise RuntimeError('making again does not end: %s' % done[-6:])


for v in view:                                                  # (the ones settle() left, and the ones the film does not stand on)
    deps.carry(run, v, by='reopen/r1', why='stand-in: its lock was made again on the new data', g=deps.load(run))
g4 = deps.load(run)
shut = [r for r in deps.film_stale(g4) if r['state'] in ('superseded', 'mixed')]
no = {(r['result'], x): deps.kept_check(g4, r['result'], x)[1] for r in shut for x in (r['on'] if isinstance(r['on'], list) else [r['on']]) if isinstance(x, str)}
print('ONE DOOR: not kept, on neither ground (%d): %s' % (len(no), '; '.join('%s on %s: %s' % (k[0], k[1], v) for k, v in sorted(no.items()))[:1500]), flush=True)
size = len((run / deps.LOG).read_text())
told = [deps.carry(run, i, by='reopen/r1', why='stand-in: asked again', g=g4, statement=SAYS(i)) for i in sorted({r['result'] for r in shut})]
ck.true('ONE DOOR: who is still on a replaced version after carry() are authors only (%s); for each the door says why (no result with a check record that a program '
        'made from its work holds for what changed), and the author\'s statement does not open it either: nothing is written' % ', '.join(sorted({r['result'] for r in shut})),
        all(r.get('class') == 'authored' for r in shut) and all(no.values()) and bool(no) == bool(shut) and told == [None] * len(told)
        and len((run / deps.LOG).read_text()) == size, [no, [r['result'] for r in shut if r.get('class') != 'authored']])
again_ = remake()
print('    written again by the stand-in, and made again from that: %s' % ', '.join(again_), flush=True)
g4 = deps.load(run)
bad = deps.film_stale(g4)
loose = deps.findings(bad)
print('kept without being asked: %d author(s), a finding each: %s' % (len(loose), ', '.join(f['result'] for f in loose)), flush=True)
ck.true('with every author kept by a recorded decision or written again, and none asked, nothing stale is left in the film but the film check does NOT hold: the '
        'verdict is `findings` (%d), the proof\'s test is not ok and says NOT VERIFIED' % len(loose),
        deps.ok(bad) and not [r for r in bad if r['state'] in ('superseded', 'mixed')] and bool(loose) and deps.verdict(bad) == 'findings'
        and deps.proof_result(g4)['ok'] is False and 'NOT VERIFIED' in deps.proof_result(g4)['says'], [r for r in bad if r['state'] in ('superseded', 'mixed')][:3])
for v in view:                                                  # (each author is asked again and says that nothing depends on the change)
    deps.carry(run, v, by='reopen/r1', why='stand-in: asked again', g=deps.load(run), statement=SAYS(v))
g4 = deps.load(run)
bad = deps.film_stale(g4)
ck.true('with every author asked again and kept on its own statement the film check passes (%s); it lists them (%d), each with whose statement it is and the result '
        'that checked it, and what is only assumed (%d)' % (deps.verdict(bad), len({r['result'] for r in bad if r['state'] == 'carried'}),
                                                              len({r['result'] for r in bad if r['state'] == 'assumed'})),
        deps.verdict(bad) in deps.PASSES and not deps.findings(bad) and (deps.verdict(bad) == 'holds?') == bool(deps.assumed(bad)['n'])
        and all(r['statement']['by'] for r in bad if r['state'] == 'carried' and not r.get('lapsed'))
        and all((g4.current(r['result'])['carried'].get('check') or {}).get('is') for r in bad if r['state'] == 'carried' and not r.get('lapsed')),
        [r for r in bad if r['state'] in ('superseded', 'mixed', 'unverified')][:3])
pr = deps.proof_result(g4)
ck.true('proof_result() is the test for a proof: ok only for `holds` (None for `holds?`: the count is said), a sentence that says a statement is no verification, a table',
        pr['verdict'] in deps.PASSES and pr['ok'] is (True if pr['verdict'] == 'holds' else None) and 'which is no verification' in pr['says']
        and pr['table']['rows'] is not None and (pr['verdict'] == 'holds' or 'NOT TOLD BY THE RECORD' in pr['says']), [pr['verdict'], pr['ok'], pr['says'][:300]])

# one result deliberately left as it was: the log goes back to the change, and everything is made again but that one
for keep in [i for i in ('sound', next(iter(frames))) if i in sure]:
    (run / deps.LOG).write_text(changed)
    for rid in todo:
        if rid != keep:
            again(deps.load(run), rid)
    for v in view:
        deps.carry(run, v, by='reopen/r1', why='stand-in: asked again', g=deps.load(run), statement=SAYS(v))
    g5 = deps.load(run)
    bad = deps.film_stale(g5)
    ck.true('left as it was: %s (everything else made again) is found by the film check' % keep,
            not deps.ok(bad) and keep in {r['result'] for r in bad if r['state'] == 'superseded'}, bad[:2])
    again(g5, keep)
    for rid in [r['result'] for r in rows if r['state'] == 'stale' and pos[r['result']] > pos[keep]]:
        again(deps.load(run), rid)
    remake()                                                    # (the authors the door did not keep write again; what was made from that is made again)
    for v in view:                                              # (a decision whose checking lock was made again since is asked again, on the lock in use)
        deps.carry(run, v, by='reopen/r1', why='stand-in: asked again', g=deps.load(run), statement=SAYS(v))
    ck.true('... and passes again once %s and what follows from it are made again and the authors the door did not keep have written again' % keep,
            deps.verdict(deps.film_stale(deps.load(run))) in deps.PASSES,
            [r for r in deps.film_stale(deps.load(run)) if r['state'] in ('superseded', 'mixed', 'unverified')][:3])
ck.end('deps_joined: the scheduler keeps the record with config deps and nothing without it; the four links are there; a replaced version of the data '
       'fails the film check until everything invalid() named is made again and every author in view is kept through the one door or has written again, and a '
       'left-over is found')
