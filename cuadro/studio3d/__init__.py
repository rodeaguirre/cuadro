"""Small CPU 3D studio: signed-distance primitives on a floor, rendered with NumPy."""
from .world import World, MATERIALS, srgb, axes_along  # noqa: F401
from .render import Camera, Lighting, Result, render, planks, solid_floor, sky, NIGHT  # noqa: F401
from . import sdf  # noqa: F401
