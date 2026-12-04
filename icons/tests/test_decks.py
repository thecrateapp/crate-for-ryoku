"""Decks, Crate's DJ app, wears its own mark in crate-icons.

run: python3 -m pytest icons/tests -q
"""
import os
import re
import subprocess
import sys

import pytest

ICONS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ICONS)

import build_icons  # noqa: E402

BRAND = os.path.join(os.path.dirname(ICONS), "brand")
DIRS = ["16x16", "22x22", "24x24", "32x32", "scalable"]


@pytest.fixture(scope="module")
def theme(tmp_path_factory):
    out = tmp_path_factory.mktemp("theme")
    build_icons.main(str(out), os.path.join(BRAND, "crate-logo.svg"))
    return out


def outlines(svg):
    return re.findall(r' d="([^"]+)"', svg)


@pytest.mark.parametrize("size", DIRS)
def test_decks_has_an_icon_in_every_size(theme, size):
    icon = (theme / size / "apps" / "app.cratemusic.decks.svg").read_text()
    # the small sizes take the mark's heavier cut
    source = "decks-logo.svg" if size == "scalable" else "decks-favicon.svg"
    assert outlines(icon) == outlines(open(os.path.join(BRAND, source)).read())
    assert 'fill-rule="evenodd"' in icon


def test_decks_sits_in_the_same_box_as_crate(theme):
    def box(name):
        svg = (theme / "scalable" / "apps" / f"{name}.svg").read_text()
        return svg.split(">", 1)[0], re.search(r"translate\([^)]*\) scale\([^)]*\)", svg)[0]

    assert box("app.cratemusic.decks") == box("app.cratemusic.crate")


def test_decks_icon_renders(theme):
    path = theme / "scalable" / "apps" / "app.cratemusic.decks.svg"
    out = subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", str(path)], capture_output=True, check=True).stdout
    assert out[:8] == b"\x89PNG\r\n\x1a\n"
