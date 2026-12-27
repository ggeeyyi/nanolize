# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""closeup: people seen close. One shared hand that every scene of a film reuses, performance layers on top of
authored animation, and contact locking. Optional: a film uses it only when a contract has a close-up of a hand
or a body. Read `~/kit/closeup/README.md` first.

    hand     numbers and kinematics of the hand, grips fitted to an object (numpy only, no Blender)
    seen     what a viewer sees of the hand and of a fitted grip, in numbers with their ranges (numpy only)
    skin     the detail of the skin as baked maps: relief, colour, nails (numpy only)
    build    the hand in Blender: mesh, bones, skin, sleeve, keyed poses and grips
    perform  performance layers on top of the keys an author wrote (works on any rig)
    contact  pin a point of a body to a target over a frame range and report the largest error (any rig)
    look     a small studio that renders the hand alone, to look at it before it goes into a scene
    extract  how the hand asset was cut from its CC0 source (run once; scenes never need it)

Contracts that specify a hand, body or contact direct sessions to this kit. The experimental hand is
disabled by default. Set `closeup_hand` in config.json to enable it. Use seen.py to screen geometry,
then review the rendered grip from the intended angle with judge/close/hand.json. Check that the
fingers remain distinct at table height and in closed grips, even when all measurements pass.
Contact locking and the performance layers need no hand and are offered without the switch.
"""


def feasible(sites, *, root_m, links_m):
    """Before pinning a chain, test reach at the planned holds assuming free joints. The longest link
    can fold back no farther than the other links together. Yield site, distance, least and most, in m."""
    import math
    if not (isinstance(root_m, list) and len(root_m) == 3 and isinstance(links_m, list) and links_m
            and all(type(x) in (int, float) and math.isfinite(x) for x in root_m + links_m)
            and min(links_m) > 0):
        raise ValueError('give root_m as xyz and links_m as a list of positive link lengths')
    far = math.fsum(links_m)
    near = max(0., 2 * max(links_m) - far)
    for name, ball in sites.items():
        yield name, math.dist(root_m, ball[:3]), near, far
