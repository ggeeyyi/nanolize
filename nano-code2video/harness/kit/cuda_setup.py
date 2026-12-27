# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Switch Cycles to the GPU (CUDA) in headless Blender. Call once the scene exists:

    import sys; sys.path.insert(0, "/home/c2v/kit"); import cuda_setup
    print(cuda_setup.enable_cuda(bpy.context.scene))   # returns the names of the GPU devices in use

With --factory-startup no saved preferences are loaded, so every script that renders has to do this.
If no GPU device is enabled, Cycles renders on the CPU without reporting an error.

A task that renders nothing (the scheduler's save tasks: they build a scene and save it for a comparison of
geometry, and say so with C2V_NO_RENDER=1 in their command line) is given no GPU, and the scene's own build code may
call enable_cuda all the same: an author is told to call it once the scene exists. There the missing device is a
note (NOTES, and one printed line), not an error: the scene gets the settings it would get on a GPU node and the call
returns no device. Without that word in the environment nothing differs: a missing device is an error, as it must be
for anything that renders.

Only the missing device is a note. It is told by what the library reports and by nothing else: the list of devices
that Cycles holds after refresh_devices() has none of type CUDA, the fact on which this function has always raised.
No error is caught here, so whatever else the setup raises (whatever its words) ends the task, with or without
C2V_NO_RENDER."""
import os

import bpy

NOTES = []          # one entry per call that found no device in a task that renders nothing


def no_render():
    """True in a task that was started to build and save, and to render nothing."""
    return os.environ.get("C2V_NO_RENDER") == "1"


def _noted(scene):
    """No CUDA device is listed and the task renders nothing. What is saved with the file is as on a GPU node; the
    device itself is a preference of the process and is switched on again by whatever renders the saved file (the
    lock, the farm's workers: they call enable_cuda too)."""
    scene = scene or bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.use_auto_tile = False
    NOTES.append("no CUDA device found")
    print("CUDA_SETUP no CUDA device found: this task renders nothing, the device is not switched on", flush=True)
    return []


def enable_cuda(scene=None):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    names = []
    for d in prefs.devices:
        d.use = d.type == "CUDA"
        if d.use:
            names.append(d.name)
    if not names and no_render():
        return _noted(scene)
    if not names:
        raise RuntimeError("no CUDA device found")
    scene = scene or bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    # One tile per frame. With automatic tiling a 3840 x 2160 frame is rendered as four tiles and the scene's time
    # limit then applies to each tile, so a frame may take four times its limit. An 80 GB card holds the frame at once.
    scene.cycles.use_auto_tile = False
    return names
