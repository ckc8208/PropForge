# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared constants for PropForge (values unchanged from the prototype)."""

LOG_PREFIX = "[PropForge]"

RENDER_SIZE = 1024
RENDER_SAMPLES = 64
REVIEW_LIGHT_POWER_SCALE = 0.25  # Two stops less light; keep the original ratios.
WHITE_CLIP_LIMIT_PERCENT = 0.5
UV_EPS = 1.0e-6
UV_AREA_EPS = 1.0e-14
OVERLAP_REL_EPS = 1.0e-8
VIEW_DIRECTIONS = (
    ("01_front.png", (0.0, -1.0, 0.0)),
    ("02_back.png", (0.0, 1.0, 0.0)),
    ("03_three_quarter.png", (1.0, -1.0, 0.65)),
    ("04_top.png", (0.0, 0.0, 1.0)),
)
