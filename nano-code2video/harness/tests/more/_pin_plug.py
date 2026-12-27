# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Stand-ins of pin_texts.py (PLUG of _scene.py): the joined stand-ins (_all_plug.py), which play one long take, for a
scene of several shots as well. Such a scene keeps the shots its lead planned (the joined plug would cut the
contract to one shot), and in a data-led scene the lead's program is run, as the joined plug does, so that the
data is the data of the contract that is handed in. Every other task is played by the joined plug. Not a test."""
import runpy
from pathlib import Path

import lib

ALL = runpy.run_path(str(Path(__file__).resolve().parent / '_all_plug.py'))


def task_done(name, t, w, role):
    if role[0] in ('lead', 'solo') and (w / 'out' / 'contracts.json').is_file() and int(lib.cfg('max_shots') or 0) != 1:
        if lib.cfg('data'):
            ALL['DATA']['program'](w)
        return None
    return ALL['task_done'](name, t, w, role)
