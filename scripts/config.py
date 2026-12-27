"""Shared settings. All lengths are millimetres (1 Blender unit = 1 mm)."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STL_DIR = os.path.join(ROOT, "stl")
RENDER_DIR = os.path.join(ROOT, "renders")

BUILD_VOLUME = (220, 220, 250)   # AnkerMake M5C
TARGET_TRIS = 260_000            # per piece, after decimation
MIN_OPENING = 30                 # smallest swim-through size
