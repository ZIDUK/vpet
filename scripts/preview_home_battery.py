#!/usr/bin/env python3
"""Capture the real Home composition with deterministic battery states."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from PIL import Image
from core.pet import Pet
from display_profiles import get_display_profile
from scripts.sim_renderer import render_frame


def main():
    output = ROOT / "out/home-battery"
    output.mkdir(parents=True, exist_ok=True)
    pet = Pet(species="rookie", state="live")
    pet.stats.update(h=80, e=80, p=80)
    frames = []
    for level in (3, 2, 1, 0, -1):
        frame = render_frame(ROOT / "build-tdisplay", pet, pet_x=76, battery_level=level,
            current_datetime=(2026, 10, 31, 12, 0), profile=get_display_profile("tdisplay"))
        frame.save(output / ("home-battery-" + str(level) + ".png"))
        frames.append(frame.resize((720, 405), Image.Resampling.NEAREST))
    frames[0].save(output / "home-large.png")
    sheet = Image.new("RGB", (720, 405 * len(frames)))
    for index, frame in enumerate(frames):
        sheet.paste(frame, (0, index * 405))
    sheet.save(output / "levels.png")
    print(output / "home-large.png")


if __name__ == "__main__":
    main()
