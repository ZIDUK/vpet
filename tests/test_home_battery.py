"""Battery voltage bands and real firmware/simulator corner pixels."""
import io
from pathlib import Path
import subprocess

from PIL import Image, ImageChops
import pytest

from core.pet import Pet
from display_profiles import get_display_profile
from scripts import build, build_tdisplay
from scripts.battery_renderer import BOX, draw_battery
from scripts.sim_renderer import render_frame

ROOT = Path(__file__).resolve().parents[1]


def test_real_battery_monitor_cadence_calibration_and_rollover(tmp_path):
    firmware = ROOT / "firmware/t-display"
    binary = tmp_path / "monitor"
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
        "-I" + str(ROOT / "tests/battery_stubs"), "-I" + str(firmware / "include"),
        "-I" + str(firmware / "lib/vpet_core/src"), str(ROOT / "tests/battery_monitor.cpp"),
        str(firmware / "src/BatteryMonitor.cpp"), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


@pytest.fixture(scope="module")
def battery_pixels(tmp_path_factory):
    root = tmp_path_factory.mktemp("battery-pixels")
    build.main(profile_name="tdisplay", output_dir=root / "sim")
    build_tdisplay.build(ROOT, root / "sim", root / "data", root / "include/generated")
    core = ROOT / "firmware/t-display/lib/vpet_core/src"
    binary = root / "render"
    subprocess.run(["c++", "-std=c++17", "-O2", "-I" + str(ROOT / "tests/asset_stubs"),
                    "-I" + str(root / "include"), "-I" + str(ROOT / "firmware/t-display/include"),
                    "-I" + str(core), str(ROOT / "tests/battery_pixels.cpp"),
                    str(ROOT / "firmware/t-display/src/Renderer.cpp"),
                    str(ROOT / "firmware/t-display/src/AssetStore.cpp"),
                    *[str(core / "vpet" / (name + ".cpp")) for name in ("Motion", "PetState", "Nutrition")],
                    "-o", str(binary)], check=True)
    return root, binary


def board(root, binary, level, mode="idle", x=76):
    return Image.open(io.BytesIO(subprocess.check_output(
        [str(binary), str(root / "data"), str(level), mode, str(x)]))).convert("RGB")


def test_battery_voltage_filter_invalid_input_and_hysteresis(battery_pixels):
    subprocess.run([str(battery_pixels[1])], check=True)


@pytest.mark.parametrize("mode", ["idle", "sleep", "dead"])
@pytest.mark.parametrize("level", [-1, 0, 1, 2, 3])
def test_actual_renderer_matches_battery_pixels(battery_pixels, mode, level):
    root, binary = battery_pixels
    actual = board(root, binary, level, mode)
    expected = board(root, binary, 0, mode)
    draw_battery(expected, level)
    assert actual.tobytes() == expected.tobytes()


def test_battery_stays_off_status_split(battery_pixels):
    root, binary = battery_pixels
    assert board(root, binary, 0, "panel").tobytes() == board(root, binary, 3, "panel").tobytes()


@pytest.mark.parametrize("language", ["ES", "EN"])
def test_sim_battery_only_changes_corner_without_mutating_pet(battery_pixels, language):
    root, _ = battery_pixels
    pet = Pet(species="rookie", state="live")
    pet.stats.update(h=80, e=80, p=80)
    pet.language = language
    before = pet.to_dict()
    kwargs = dict(profile=get_display_profile("tdisplay"), current_datetime=(2026, 10, 31, 12, 0))
    empty = render_frame(root / "sim", pet, battery_level=0, **kwargs)
    full = render_frame(root / "sim", pet, battery_level=3, **kwargs)
    assert ImageChops.difference(empty, full).getbbox() == (217, 123, 230, 129)
    assert pet.to_dict() == before
    panel = render_frame(root / "sim", pet, panel_mode="status", battery_level=3, **kwargs)
    assert panel.tobytes() == render_frame(root / "sim", pet, panel_mode="status", **kwargs).tobytes()
    expected = empty.copy()
    draw_battery(expected, 3)
    assert expected.tobytes() == full.tobytes()


def test_walking_pet_never_overlaps_battery_corner(battery_pixels):
    root, binary = battery_pixels
    reference = board(root, binary, 3, x=0).crop(BOX)
    for x in (0, 76, 152):
        frame = board(root, binary, 3, x=x)
        # Includes the transparent corner pixels: no part of the pet enters the badge box.
        assert frame.crop(BOX).tobytes() == reference.tobytes()
    assert BOX == (213, 120, 237, 132)
