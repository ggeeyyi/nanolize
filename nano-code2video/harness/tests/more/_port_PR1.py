# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What the tests port_PR1_* share where the backend `local` meets the part that knows the cards of a local machine.

A tree may hold that part (node/machine.py with its rules and the site keys `local.gpus`, `local.sessions`, ...).
It asks more of a local site than the backend alone does: the site names its cards (`local.gpus`, a list; only its
shape is looked at, so `[0]` needs no card and no driver). A test of the backend gives exactly that, and only in a
tree that asks for it: a tree without that part refuses `local.gpus` as no site key. Nothing here needs a card, a
driver, a model or a login.

cards(siteconf)          whether the tree holds that part
group(siteconf, state)   the group `local` of a test's site file
stamp(run)               RUN/stamp.json of a run that was made on a site with the backend `local`
"""
import json
from pathlib import Path


def cards(siteconf):
    """Whether this tree holds the part that knows the cards of a local machine (its site key is known)."""
    return 'local.gpus' in getattr(siteconf, 'LOCAL', {})


def group(siteconf, state, **more):
    """The group `local` of a site file with `"backend": "local"`: `state`, and in a tree that knows the key the
    one key of the other part that must be there, `gpus`."""
    out = dict(state=str(state), **more)
    if cards(siteconf):
        out.setdefault('gpus', [0])
    return out


def stamp(run, models='both'):
    """Writes RUN/stamp.json as pool/mkrun.py writes it on a site with the backend `local`: a run made by hand in a
    test of the backend is a run of that site, and says so. Returns the file."""
    f = Path(run) / 'stamp.json'
    f.write_text(json.dumps(dict(backend='local', models=models)))
    return f
