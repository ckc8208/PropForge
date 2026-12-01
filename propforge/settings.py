# SPDX-License-Identifier: GPL-3.0-or-later
"""Render settings: validation and GPU back-end selection (pure Python, no bpy).

Defaults equal the v0.1.0 behaviour: CPU, 1024 x 1024 px, 64 samples.
"""

from dataclasses import dataclass

from .constants import RENDER_SAMPLES, RENDER_SIZE

DEVICES = ('CPU', 'GPU')
# Preferred Cycles compute back-ends, best first.
GPU_BACKENDS = ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI')
MIN_RESOLUTION, MAX_RESOLUTION = 64, 8192
MIN_SAMPLES, MAX_SAMPLES = 1, 4096


@dataclass(frozen=True)
class RenderSettings:
    device: str = 'CPU'
    resolution: int = RENDER_SIZE
    samples: int = RENDER_SAMPLES


def validate_render_settings(device='CPU', resolution=RENDER_SIZE, samples=RENDER_SAMPLES):
    """Return RenderSettings or raise ValueError with a user-readable message."""
    if device not in DEVICES:
        raise ValueError(f"Render device must be one of {', '.join(DEVICES)} (got {device!r}).")
    for label, value, low, high in (('Resolution', resolution, MIN_RESOLUTION, MAX_RESOLUTION),
                                    ('Samples', samples, MIN_SAMPLES, MAX_SAMPLES)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f'{label} must be a whole number (got {value!r}).')
        if not low <= value <= high:
            raise ValueError(f'{label} must be between {low} and {high} (got {value}).')
    return RenderSettings(device, resolution, samples)


def settings_from_scene(scene):
    return validate_render_settings(scene.propforge_render_device,
                                    scene.propforge_resolution,
                                    scene.propforge_samples)


def pick_gpu_backend(available, preferred=None):
    """Best usable back-end from `available` (iterable of names), or None.

    `preferred` wins when it is available; otherwise GPU_BACKENDS order applies.
    """
    usable = set(available)
    if preferred in usable:
        return preferred
    for backend in GPU_BACKENDS:
        if backend in usable:
            return backend
    return None


def resolve_device(requested, available_backends, preferred=None):
    """Return (device, backend, note). GPU falls back to CPU when none is usable."""
    if requested != 'GPU':
        return 'CPU', None, ''
    backend = pick_gpu_backend(available_backends, preferred)
    if backend is None:
        return 'CPU', None, 'No usable GPU was found; rendered on CPU instead.'
    return 'GPU', backend, ''
