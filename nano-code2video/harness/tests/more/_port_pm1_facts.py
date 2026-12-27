# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The facts of the machine of a run of the backend `local`, for the tests of the seam that make such a run by
hand (tests/more/port_pm1_seam.py; tests/more/port_pm1_scene.py through its plug). The part that measures a machine
(node/machine.py, where the tree has it) writes them to RUN/machine.json, and the scheduler of a local run does not
start without them. A test measures nothing. This is the stand-in of that part's own tests, whole: one card that no
node has, and the factor 1.0, which changes no clock. On a tree without that part nothing reads the file."""
import json

FACTS = json.loads(
    '{"all_gpus": 1, "at": 1.0, "bench": {"at": 1.0, "first_s": 5.0, "high": 768, "id": "4fb3ff8921e7", "low": 128, "per_sample_s": 0.02736, "size": [1920, 1080]}, '
    '"blender": "4.5.17 LTS", "cpu_threads": 16, "driver": "000.00", "factor": 1.0, "frame_seconds": "stretched", "gpu_cache": true, '
    '"gpus": [{"bench": {"at": 1.0, "first_s": 5.0, "per_sample_s": 0.02736}, "index": 0, "minor": 240, "name": "TEST CARD 24GB", "total_mb": 24564, "used_mb": 300, '
    '"uuid": "GPU-00000000-1111-2222-3333-000000000000"}], "host": "testbox", "limits": {"renders": 1, "seats_per_gpu": 2, "sessions": 4, "source": {}}, '
    '"memory": {"headroom_mb": 1024, "process_mb": 5120}, "ram_mb": 64000, "reference": {"bench": "4fb3ff8921e7", "blender": "4.5.17 LTS", '
    '"card": "NVIDIA H100 80GB HBM3", "driver": "535.216.03", "measured": "2026-12-24: the median of 7 runs, each alone on one of two cards '
    '(0.02708 to 0.02743 s); with both cards of the node busy 0.02736 to 0.02791 s", "per_sample_s": 0.02736, "total_mb": 81559}, "version": 1}')
