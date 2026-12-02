"""Render custom_components/foll_smart/brand/icon.svg to the PNGs Home Assistant loads.

uv run --no-project --with resvg-py python scripts/render_brand.py
"""

from pathlib import Path

import resvg_py

BRAND = Path(__file__).resolve().parents[1] / "custom_components/foll_smart/brand"
# Material on-surface colours for light and dark theme
COLORS = {"icon": "#424242", "dark_icon": "#E0E0E0"}

svg = (BRAND / "icon.svg").read_text(encoding="utf-8")
for name, color in COLORS.items():
    for suffix, size in (("", 256), ("@2x", 512)):
        png = resvg_py.svg_to_bytes(svg_string=svg.replace("currentColor", color), width=size, height=size)
        (BRAND / f"{name}{suffix}.png").write_bytes(bytes(png))
        print(f"{name}{suffix}.png")
