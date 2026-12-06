"""Orca (the agent IDE) wears a whale in crate-icons, under both names the
desktop looks it up by.

run: python3 -m pytest icons/tests -q
"""
import os
import subprocess
import sys

import pytest

ICONS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ICONS)

import build_icons  # noqa: E402

DIRS = ["16x16", "22x22", "24x24", "32x32", "scalable"]


@pytest.fixture(scope="module")
def theme(tmp_path_factory):
    out = tmp_path_factory.mktemp("theme")
    build_icons.main(str(out), os.path.join(os.path.dirname(ICONS), "brand", "crate-logo.svg"))
    return out


# the dock resolves the window class "orca" to either desktop entry
@pytest.mark.parametrize("name", ["orca", "orca-ide"])
@pytest.mark.parametrize("size", DIRS)
def test_orca_is_the_whale_in_every_size(theme, size, name):
    source = "whale-small.svg" if size in ("16x16", "22x22", "24x24") else "whale.svg"
    assert (theme / size / "apps" / f"{name}.svg").read_text() == open(os.path.join(ICONS, "orca", source)).read()


def test_the_whale_is_white_ink_with_a_cyan_accent_and_renders(theme):
    path = theme / "scalable" / "apps" / "orca-ide.svg"
    text = path.read_text()
    assert build_icons.FG in text and build_icons.CYAN_HI in text
    assert "clipPath" not in text and "<mask" not in text  # QtSvg draws neither
    out = subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", str(path)], capture_output=True, check=True).stdout
    assert out[:8] == b"\x89PNG\r\n\x1a\n"


def test_the_whale_is_credited(theme):
    for text in ((theme / "CREDITS").read_text(), open(os.path.join(os.path.dirname(ICONS), "NOTICE")).read()):
        assert "Emoji One" in text and "CC BY 4.0" in text
