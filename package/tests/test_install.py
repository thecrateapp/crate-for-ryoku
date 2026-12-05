"""What install.sh does to the desktop's look, on a first install and on an update.

Every Ryoku command is a fake that records its arguments; HOME is a temporary
folder and nothing on this machine changes.

run: python3 -m pytest package/tests
"""
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1]
FAKES = ["ryoku", "ryoku-hub", "ryoku-shell", "ryoku-host", "fc-cache", "systemctl"]
QUIET = ["--no-wallpapers", "--no-lockscreen"]
APPLY = "ryoku-hub rice apply crate"
ICONS = "ryoku-hub desktop icon-theme set crate-icons"


class Desktop:
    def __init__(self, root: Path):
        self.release = root / "release"
        self.home = root / "home"
        self.bin = root / "bin"
        self.log = root / "calls.log"
        self.state = self.home / ".local/state/crate-for-ryoku"
        for folder in ("theme/crate", "theme/fonts", "rice/crate", "apps/zapfast", "shell", "plugin/crate-mark"):
            (self.release / folder).mkdir(parents=True)
            (self.release / folder / "keep").write_text("")
        for name in ("apps/zapfast/Crate.json", "apps/zapfast/chat.webp", "shell/eza-theme.yml"):
            (self.release / name).write_text("{}")
        (self.release / "plugin/crate-mark/manifest.json").write_text('{\n  "version": "1.0.0"\n}\n')
        (self.release / "VERSION").write_text("9.9.9\n")
        (self.release / "apps.sh").write_text("exit 0\n")
        (self.release / "crate-presence.sh").write_text('echo "crate-presence" >> "$CALLS"\n')
        shutil.copy(PACKAGE / "install.sh", self.release / "install.sh")
        self.bin.mkdir()
        self.home.mkdir()
        for name in FAKES:
            fake = self.bin / name
            fake.write_text(
                "#!/bin/sh\n"
                f'echo "{name} $*" >> "$CALLS"\n'
                'if [ "$1 $2" = "plugin list" ] && [ -n "$PLUGIN_HAVE" ]; then echo "crate-mark $PLUGIN_HAVE"; fi\n'
            )
            fake.chmod(fake.stat().st_mode | stat.S_IXUSR)

    def install(self, *options, plugin_have="1.0.0", icons=False):
        self.log.write_text("")
        env = {
            "HOME": str(self.home),
            "PATH": f"{self.bin}:/usr/bin:/bin",
            "CALLS": str(self.log),
            "PLUGIN_HAVE": plugin_have,
        }
        quiet = QUIET if icons else [*QUIET, "--no-icons"]
        subprocess.run(["bash", str(self.release / "install.sh"), *quiet, *options], env=env, check=True, capture_output=True)
        return self.log.read_text().splitlines()


@pytest.fixture
def desktop(tmp_path):
    return Desktop(tmp_path)


def test_a_first_install_applies_the_crate_look(desktop):
    calls = desktop.install("--no-plugin")
    assert APPLY in calls and ICONS not in calls  # --no-icons
    assert (desktop.state / "version").read_text().strip() == "9.9.9"


def test_an_update_leaves_the_look_as_it_is(desktop):
    desktop.install("--no-plugin")
    calls = desktop.install("--no-plugin")
    assert APPLY not in calls
    assert not any(call.startswith("ryoku-shell theme") for call in calls)
    # the new icons are still indexed
    assert "ryoku-shell reload" in calls


def test_installing_over_a_no_apply_install_does_not_apply_either(desktop):
    desktop.install("--no-plugin", "--no-apply")
    assert APPLY not in desktop.install("--no-plugin")


def test_reapply_applies_the_look_again(desktop):
    desktop.install("--no-plugin")
    assert APPLY in desktop.install("--no-plugin", "--reapply")


def test_an_update_keeps_the_icon_theme_you_chose(desktop):
    (desktop.release / "icons/crate-icons").mkdir(parents=True)
    (desktop.release / "icons/crate-icons/index.theme").write_text("")
    options = ("--no-plugin", "--no-auto-icons")
    assert ICONS in desktop.install(*options, icons=True)
    assert ICONS not in desktop.install(*options, icons=True)


def test_an_update_does_not_move_or_show_the_bar_mark_again(desktop):
    desktop.install()
    (desktop.state / "crate-present").write_text("shown")
    calls = desktop.install()
    assert not any(call.startswith("ryoku-shell bar") for call in calls)
    assert (desktop.state / "crate-present").exists()


def test_a_new_bar_plugin_version_is_placed_again(desktop):
    desktop.install()
    calls = desktop.install(plugin_have="0.9.0")
    assert "ryoku-shell bar move crate-mark --section left --after launcher" in calls
