"""Render the complete configuration in an isolated home, without running hooks."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("chezmoi"), "chezmoi is needed for rendering")
class ConfigRenderingTests(unittest.TestCase):
    def test_full_scratch_apply_and_portable_paths(self):
        with tempfile.TemporaryDirectory(prefix="dotfiles-render-") as temp:
            home = Path(temp) / 'home with spaces and "quotes"'
            home.mkdir()
            command = [shutil.which("chezmoi"), "--config", "/dev/null", "--config-format", "toml",
                       "--source", str(ROOT), "--destination", str(home),
                       "--cache", str(Path(temp) / "cache"),
                       "--persistent-state", str(Path(temp) / "state.boltdb")]
            for action in ("apply", "verify"):
                result = subprocess.run(command + [action, "--exclude", "scripts"],
                                        env=dict(os.environ, HOME=str(home)),
                                        capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
            # Parse the actual rendered output, not raw chezmoi templates.
            for path in home.rglob("*"):
                if path.is_symlink() or not path.is_file():
                    continue
                if path.suffix == ".json":
                    json.loads(path.read_text())
                elif path.suffix == ".toml":
                    tomllib.loads(path.read_text())
            noctalia = json.loads((home / ".config/noctalia/settings.json").read_text())
            self.assertEqual(noctalia["general"]["avatarImage"], str(home / ".face"))
            self.assertEqual(noctalia["wallpaper"]["directory"], str(home / "Pictures/Wallpapers"))
            planner = tomllib.loads((home / ".config/planner/settings.toml").read_text())
            self.assertEqual(planner["colors"]["file"], str(home / ".config/planner/noctalia-colors.toml"))
            gtk = (home / ".gtkrc-2.0").read_text()
            self.assertIn('include ' + json.dumps(str(home / ".gtkrc-2.0.mine")), gtk)
            bookmarks = (home / ".config/gtk-3.0/bookmarks").read_text().splitlines()
            self.assertIn((home / "School Projects").as_uri() + " School Projects", bookmarks)
            self.assertIn((home / "Documents").as_uri() + " Documents", bookmarks)
            if shutil.which("niri"):
                result = subprocess.run([shutil.which("niri"), "validate", "--config",
                                         str(home / ".config/niri/config.kdl")],
                                        capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
