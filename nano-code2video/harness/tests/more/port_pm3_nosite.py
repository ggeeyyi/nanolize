# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A program of v0.1.0 that loads with no site file in reach still loads without one (the walk of an independent comparison's
class "readers", made a test).

Every Python program of the tree outside tests/ and kit/ is loaded in a process of its own, as a module, with the
arguments `EMPTY_FOLDER 10`, after c2vtree was loaded as its callers do (the loader is that comparison's, word for word). No
site file is in reach: C2V_SITE names a file that is not there, and the home is an empty folder. What is kept of
each program is one letter:
  L  it loads
  S  it stops with the one message that begins `c2v site settings:` (it reads the site file when it is loaded)
  E  it ends otherwise before it has loaded (an argument it lacks, a folder that is empty)
  T  it does not end within 40 s (it runs on)
REF below is what the programs of v0.1.0 did: measured with this file on v0.1.0 itself (one run:
56 load, 44 read the site, 9 end otherwise, none runs on). The rule:
1. every program of v0.1.0 is still there;
2. a program that v0.1.0 loads without a site file (L) still loads without one;
3. a program of v0.1.0 that did not stop with the site message (L, E, T) does not stop with it now: no program
   of the old path has begun to read the site file when it is loaded.
A program that v0.1.0 has not is listed with its letter in the output and is not judged here (a new program that
reads the site when it is loaded is for a person to judge).

No scheduler is asked, no session is started, no login is read (there is no site file to name one)."""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
REF = dict(
    L='''
c2vtree.py checks/animatic.py checks/closure.py checks/looked.py checks/pilots.py checks/qcheck.py
checks/qcsort.py common/failure.py common/farmfit.py common/farmprice.py common/fileio.py common/flow.py
common/fq.py common/runnames.py configref.py docs/mapref.py drivers/adopt.py drivers/proofrun.py
drivers/variant.py filmwork/beats.py filmwork/editsafe.py filmwork/lessnote.py filmwork/master.py
filmwork/masterpeak.py filmwork/revfilm.py filmwork/revise.py filmwork/timeline.py gate.py
lanework/figureplan.py lanework/lanes.py lanework/lookfarm.py node/farmjanitor.py node/homes.py node/idle.py
node/passfit.py pool/morehomes.py pool/profiles.py pool/release.py records.py redo.py report.py siteconf.py
stages/camkind.py stages/carry.py stages/cuts.py stages/kits.py stages/scout.py stages/spare.py
stages/surfaceview.py tools/library_fetch.py tools/release/pathlist.py tools/release/scan.py
tools/release/selftest.py tools/release/snapshot.py trials/estimate.py usage.py
'''.split(),
    S='''
checks/compose.py checks/compose_report.py checks/frametiles.py checks/owner.py checks/owner_guard.py
checks/owner_review.py checks/owner_stage.py checks/owner_views.py checks/photofloor.py checks/qcact.py
checks/realcheck.py checks/timejudge.py checks/versions.py common/ask.py common/evidence.py common/lib.py
drivers/compare.py drivers/dnexp.py drivers/film.py drivers/hero.py drivers/refonly.py drivers/relock.py
drivers/relook.py drivers/second.py drivers/take.py filmwork/change_recut.py filmwork/deliver.py
lanework/lanerun.py lanework/mediumlane.py lanework/motionrank.py lanework/simlane.py lanework/soundlane.py
node/agent.py node/hold.py node/horizon.py pool/mkrun.py pool/notify.py pool/supply.py sched.py stages/ahead.py
stages/assetledger.py stages/courseuse.py stages/materialbank.py tools/addmusic.py
'''.split(),
    E='''
hero/herobuild.py node/dnexp_job.py node/mkchome.py node/pworker.py node/relook_job.py poolreport.py
tools/drystart.py tools/recut.py trials/baseline_make.py
'''.split(),
    T=''''''.split())
MSG = 'c2v site settings:'
LOADER = ('import sys, importlib.util\n'
          'f, root, d = sys.argv[1], sys.argv[2], sys.argv[3]\n'
          'sys.argv = [f, d, "10"]\n'
          'sys.path.insert(0, root)\n'
          'import c2vtree\n'
          'spec = importlib.util.spec_from_file_location("pv1_loaded", f)\n'
          'm = importlib.util.module_from_spec(spec)\n'
          'spec.loader.exec_module(m)\n'
          'print("PV1-LOADED")\n')
made = Path(tempfile.mkdtemp(prefix='port_pm3_nosite-')).resolve()
(made / 'home').mkdir()
env = {k: v for k, v in os.environ.items() if k not in ('C2V_SITE', 'PILOT_FAKE', 'SUPPLY_DRY')}
env.update(C2V_SITE=str(made / 'none' / 'site.json'), HOME=str(made / 'home'))


def one(rel):
    d = made / rel.replace('/', '_')
    d.mkdir()
    try:
        p = subprocess.run([sys.executable, '-B', '-c', LOADER, str(tree / rel), str(tree), str(d)], env=env, cwd=str(d), capture_output=True, text=True,
                           timeout=40, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return rel, 'T'
    if any(x.startswith(MSG) for x in p.stderr.strip().splitlines()):
        return rel, 'S'
    return rel, 'L' if 'PV1-LOADED' in p.stdout else 'E'


# the instrument sees a reader of the site file and a program that needs none
assert one('siteconf.py')[1] == 'L' and one('c2vtree.py')[1] == 'L', 'the loader does not load a program that reads nothing'
shutil.rmtree(made / 'siteconf.py')
shutil.rmtree(made / 'c2vtree.py')
probe = made / 'probe'
probe.mkdir()
p = subprocess.run([sys.executable, '-B', '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import siteconf; siteconf.site()', str(tree)],
                   env=env, cwd=str(probe), capture_output=True, text=True)
assert p.returncode != 0 and any(x.startswith(MSG) for x in p.stderr.strip().splitlines()), 'a site file is in reach of this test: %s' % p.stderr[-300:]

progs = sorted(str(p.relative_to(tree)) for p in tree.rglob('*.py') if '__pycache__' not in p.parts and p.relative_to(tree).parts[0] not in ('tests', 'kit'))
with ThreadPoolExecutor(8) as pool:
    now = dict(pool.map(one, progs))
for k in 'LSET':
    print('NOW %s %s' % (k, ' '.join(r for r in progs if now[r] == k)))
ref = {r: k for k, names in REF.items() for r in names}
assert len(ref) == sum(len(v) for v in REF.values()) == 109, 'the table of 84f8122 names a program twice, or not 109 programs: %d' % len(ref)
gone = sorted(r for r in ref if r not in now)
assert not gone, 'programs of 84f8122 that the tree has not: %s' % gone
worse = sorted('%s (%s on 84f8122, %s now)' % (r, k, now[r]) for r, k in ref.items() if k == 'L' and now[r] != 'L')
assert not worse, 'a program that 84f8122 loads with no site file in reach does not load without one now: %s' % worse
readers = sorted('%s (%s on 84f8122)' % (r, k) for r, k in ref.items() if k != 'S' and now[r] == 'S')
assert not readers, 'a program of 84f8122 has begun to read the site file when it is loaded: %s' % readers
new = ['%s %s' % (now[r], r) for r in progs if r not in ref]
shutil.rmtree(made, ignore_errors=True)
print('port_pm3_nosite ok: of the 109 programs of 84f8122, the %d that load with no site file in reach still load without one, and none of the %d that '
      'did not stop with the site message stops with it now (%d read the site when loaded, as on 84f8122); programs 84f8122 has not: %s' % (
          len(REF['L']), 109 - len(REF['S']), sum(1 for r in ref if now[r] == 'S'), ', '.join(new) or 'none'))
