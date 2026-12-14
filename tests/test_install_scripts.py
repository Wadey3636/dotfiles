"""Offline installer regressions. All privileged/network commands are fakes.

Run: python3 -m unittest discover -s tests -v
No installer is run against the real HOME or /etc; no packages are installed.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]

# Use an isolated PATH: commands not explicitly supplied cannot reach host tools.
FAKE = r'''
import json, os, pathlib, shutil, sys, tempfile
name = pathlib.Path(sys.argv[0]).name
args = sys.argv[1:]
root = pathlib.Path(os.environ["TEST_ROOT"])
with (root / "calls.jsonl").open("a") as log:
    log.write(json.dumps([name, *args]) + "\n")

def mapped(value):
    if value.startswith("/etc/"):
        return root / value.lstrip("/")
    return pathlib.Path(value)

def die(code=1):
    sys.exit(code)

if name == "sudo":
    cmd, *args = args
    if cmd == "pacman":
        die(int(os.environ.get("FAIL_PACMAN", "0")))
    if cmd == "visudo":
        if os.environ.get("FAIL_VISUDO_STAGE") and args[-1].startswith(str(root / "etc")):
            die(4)
        die(int(os.environ.get("FAIL_VISUDO", "0")))
    if cmd == "test":
        path = mapped(args[1])
        die(0 if (path.is_symlink() if args[0] == "-L" else path.exists()) else 1)
    if cmd == "cmp":
        try:
            die(0 if mapped(args[-2]).read_bytes() == mapped(args[-1]).read_bytes() else 1)
        except OSError:
            die()
    if cmd == "mktemp":
        parent = root / "etc/sudoers.d"
        parent.mkdir(parents=True, exist_ok=True)
        fd, path = tempfile.mkstemp(prefix=".dotfiles-pwfeedback.", dir=parent)
        os.close(fd)
        print(path)
        die(0)
    if cmd == "install":
        shutil.copyfile(mapped(args[-2]), mapped(args[-1]))
        mapped(args[-1]).chmod(0o440)
        die(0)
    if cmd == "ln":
        try:
            if os.environ.get("SUDOERS_RACE"):
                mapped(args[-1]).write_text("# concurrent edit\n")
            os.link(mapped(args[-2]), mapped(args[-1]))
        except OSError:
            die()
        die(0)
    if cmd == "rm":
        mapped(args[-1]).unlink(missing_ok=True)
        die(0)
    print("Unexpected privileged command: " + cmd, file=sys.stderr)
    die(90)
elif name == "git":
    if os.environ.get("FAIL_GIT"):
        die(12)
    if args[0] != "clone":
        die(90)
    dest = pathlib.Path(args[-1])
    dest.mkdir(parents=True)
    (dest / ".git").mkdir()
elif name == "makepkg":
    if os.environ.get("FAIL_MAKEPKG"):
        die(13)
    if os.environ.get("RUSTUP_TOOLCHAIN") != "stable":
        die(91)
    if not os.environ.get("MISSING_PARU_AFTER_BUILD"):
        (root / "bin/paru").unlink(missing_ok=True)
        (root / "bin/paru").symlink_to(root / "bin/fake")
        (root / "paru-rebuilt").touch()
elif name == "paru":
    if os.environ.get("BROKEN_PARU") and not (root / "paru-rebuilt").exists():
        die(127)
    if args != ["--version"] and os.environ.get("CHECK_AUR_TOOLCHAIN"):
        if os.environ.get("RUSTUP_TOOLCHAIN") != "stable":
            die(92)
    if args != ["--version"] and os.environ.get("FAIL_AUR"):
        die(14)
    die(int(os.environ.get("FAIL_PARU", "0")))
elif name == "curl":
    if os.environ.get("FAIL_CURL"):
        die(22)
    if os.environ.get("FAIL_PI_INSTALL"):
        print("exit 17")
    elif not os.environ.get("MISSING_PI_AFTER_INSTALL"):
        print('mkdir -p "$HOME/.pi/agent/bin"')
        print("printf '%s\\n' '#!/bin/sh' 'exit \"${FAIL_PI_VERSION:-0}\"' > \"$HOME/.pi/agent/bin/pi\"")
        print('chmod +x "$HOME/.pi/agent/bin/pi"')
elif name == "pi":
    die(int(os.environ.get("FAIL_PI_VERSION", "0")))
elif name == "rustup":
    if args == ["default"] and os.environ.get("NO_RUST_DEFAULT"):
        die(1)
    die(int(os.environ.get("FAIL_RUSTUP", "0")))
elif name == "getent":
    print("tester:x:1000:1000::" + os.environ["HOME"] + ":" + os.environ.get("LOGIN_SHELL", "/bin/bash"))
elif name == "id":
    print("tester")
elif name == "gsettings":
    if args == ["list-schemas"]:
        print("org.gnome.desktop.interface")
elif name == "systemctl":
    die(int(os.environ.get("FAIL_SYSTEMCTL", "0")))
elif name not in ("chsh", "zsh", "paru"):
    print("Unexpected command: " + name, file=sys.stderr)
    die(90)
'''


@unittest.skipIf(os.geteuid() == 0, "Installers intentionally refuse root execution")
class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="dotfiles-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.home = self.root / "home with spaces"
        self.home.mkdir()
        self.tmp = self.root / "tmp"
        self.tmp.mkdir()
        self.env = dict(os.environ)
        for key in ("DBUS_SESSION_BUS_ADDRESS", "DOTFILES_BOOTSTRAP_CONFIRM", "DOTFILES_CHANGE_SHELL"):
            self.env.pop(key, None)
        self.env.update(HOME=str(self.home), PATH=str(self.bin), TMPDIR=str(self.tmp),
                        TEST_ROOT=str(self.root), XDG_CONFIG_HOME=str(self.home / ".config"))
        fake = self.bin / "fake"
        fake.write_text(f"#!{sys.executable}\n" + FAKE)
        fake.chmod(0o755)
        for cmd in ("sudo", "git", "makepkg", "rustup", "getent", "id", "gsettings", "systemctl", "chsh", "zsh", "paru", "curl"):
            (self.bin / cmd).symlink_to(fake)
        for cmd in ("bash", "sh", "chmod", "mkdir", "mktemp", "rm", "dirname", "cmp", "install", "ln", "grep"):
            path = shutil.which(cmd)
            self.assertIsNotNone(path, cmd)
            (self.bin / cmd).symlink_to(path)

    def run_script(self, relative, *args, **overrides):
        env = self.env | overrides
        result = subprocess.run([str(self.bin / "bash"), str(ROOT / relative), *map(str, args)],
                                env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                cwd=self.root, timeout=15)
        return result

    def calls(self):
        log = self.root / "calls.jsonl"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def bootstrap(self, **overrides):
        # Render the actual chezmoi template using its real sourceDir value.
        rendered = subprocess.run([shutil.which("chezmoi"), "--config", "/dev/null",
                                   "--config-format", "toml", "--source", str(ROOT),
                                   "execute-template", "--file",
                                   str(ROOT / "run_once_installs.sh.tmpl")],
                                  capture_output=True, text=True, check=True, timeout=15)
        script = self.root / "bootstrap.sh"
        script.write_text(rendered.stdout)
        return self.run_script(script, **overrides)

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_bootstrap_requires_explicit_noninteractive_consent(self):
        result = self.bootstrap()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires confirmation", result.stderr)
        self.assertEqual(self.calls(), [])

    def test_bootstrap_and_repeat_preserve_existing_tpm(self):
        for _ in range(2):
            self.assert_success(self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes"))
        clones = [c for c in self.calls() if c[0] == "git"]
        self.assertEqual(len(clones), 1)
        self.assertEqual(clones[0][-1], str(self.home / ".tmux/plugins/tpm"))
        upgrades = [c for c in self.calls() if c[:3] == ["sudo", "pacman", "-Syu"]]
        self.assertEqual(len(upgrades), 2)
        self.assertIn("papirus-icon-theme", upgrades[0])
        self.assertIn(["rustup", "component", "add", "--toolchain", "stable", "rust-analyzer"], self.calls())
        self.assertFalse(any(c[0] in ("chsh", "gsettings", "systemctl") for c in self.calls()))
        self.assertFalse(any("-R" in c or "--noconfirm" in c for c in self.calls()))

    def test_bootstrap_stops_on_package_failure(self):
        result = self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes", FAIL_PACMAN="7")
        self.assertEqual(result.returncode, 7)
        self.assertFalse(any(c[0] in ("git", "paru", "rustup") for c in self.calls()))

    def test_bootstrap_stops_on_rust_failure(self):
        result = self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes", FAIL_RUSTUP="8")
        self.assertEqual(result.returncode, 8)
        self.assertFalse(any(c[0] in ("git", "paru") for c in self.calls()))

    def test_bootstrap_session_configuration(self):
        self.assert_success(self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes", DBUS_SESSION_BUS_ADDRESS="fake"))
        self.assertIn(["gsettings", "set", "org.gnome.desktop.interface", "icon-theme", "Papirus"], self.calls())
        self.assertIn(["systemctl", "--user", "enable", "--now", "gcr-ssh-agent.socket"], self.calls())

    def test_bootstrap_preserves_non_git_tpm(self):
        tpm = self.home / ".tmux/plugins/tpm"
        tpm.mkdir(parents=True)
        (tpm / "keep").write_text("user data")
        result = self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((tpm / "keep").read_text(), "user data")
        self.assertFalse(any(c[0] == "git" for c in self.calls()))

    def test_paru_existing_does_not_build(self):
        self.assert_success(self.run_script("scripts/install_paru.sh"))
        self.assertEqual(self.calls(), [["paru", "--version"]])

    def test_paru_build_uses_temporary_directory_and_cleans_up(self):
        (self.bin / "paru").unlink()
        (self.home / "paru").mkdir()
        (self.home / "paru/keep").write_text("untouched")
        self.assert_success(self.run_script("scripts/install_paru.sh"))
        self.assertEqual(list(self.tmp.iterdir()), [])
        self.assertEqual((self.home / "paru/keep").read_text(), "untouched")
        self.assertIn(["makepkg", "-si"], self.calls())

    def test_paru_clone_failure_never_builds_or_deletes_user_data(self):
        (self.bin / "paru").unlink()
        (self.root / "paru").mkdir()
        (self.root / "paru/keep").write_text("untouched")
        result = self.run_script("scripts/install_paru.sh", FAIL_GIT="yes")
        self.assertEqual(result.returncode, 12)
        self.assertFalse(any(c[0] == "makepkg" for c in self.calls()))
        self.assertEqual((self.root / "paru/keep").read_text(), "untouched")
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_paru_build_failure_cleans_up(self):
        (self.bin / "paru").unlink()
        result = self.run_script("scripts/install_paru.sh", FAIL_MAKEPKG="yes")
        self.assertEqual(result.returncode, 13)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_bootstrap_exports_toolchain_to_later_aur_builds(self):
        self.assert_success(self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes",
                                           CHECK_AUR_TOOLCHAIN="yes", NO_RUST_DEFAULT="yes"))
        self.assertIn(["rustup", "default", "stable"], self.calls())
        transactions = [c for c in self.calls() if c[:2] == ["sudo", "pacman"]]
        self.assertEqual(len(transactions), 1)
        for package in ("mate-polkit", "playerctl", "wireplumber", "gcr-4",
                        "nautilus", "github-cli", "steam", "obsidian"):
            self.assertIn(package, transactions[0])
        aur = [c for c in self.calls() if c[:3] == ["paru", "-S", "--needed"]]
        self.assertEqual(len(aur), 1)
        self.assertIn("r2modman-bin", aur[0])

    def test_bootstrap_preserves_existing_rust_default(self):
        self.assert_success(self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes"))
        self.assertNotIn(["rustup", "default", "stable"], self.calls())

    def test_bootstrap_with_missing_paru(self):
        (self.bin / "paru").unlink()
        self.assert_success(self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes", CHECK_AUR_TOOLCHAIN="yes"))
        self.assertIn(["makepkg", "-si"], self.calls())
        self.assertTrue(any(c[:3] == ["paru", "-S", "--needed"] for c in self.calls()))
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_bootstrap_stops_when_aur_install_fails(self):
        result = self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes", FAIL_AUR="yes")
        self.assertEqual(result.returncode, 14)
        self.assertFalse((self.home / ".tmux").exists())

    def test_paru_broken_binary_is_rebuilt(self):
        self.assert_success(self.run_script("scripts/install_paru.sh", BROKEN_PARU="yes"))
        self.assertIn(["makepkg", "-si"], self.calls())
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_paru_requires_runnable_binary_after_build(self):
        (self.bin / "paru").unlink()
        result = self.run_script("scripts/install_paru.sh", MISSING_PARU_AFTER_BUILD="yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing or cannot run", result.stderr)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_paru_standalone_upgrades_and_initializes_fresh_rustup(self):
        (self.bin / "paru").unlink()
        self.assert_success(self.run_script("scripts/install_paru.sh", NO_RUST_DEFAULT="yes"))
        self.assertIn(["sudo", "pacman", "-Syu", "--needed", "git", "base-devel", "rustup"], self.calls())
        self.assertIn(["rustup", "default", "stable"], self.calls())

    def test_helpers_reject_bad_arguments_before_changes(self):
        for helper in ("install_paru.sh", "install_zsh.sh"):
            for args in (("--typo",), ("--skip-packages", "extra")):
                result = self.run_script("scripts/" + helper, *args)
                self.assertEqual(result.returncode, 2)
        self.assertEqual(self.calls(), [])

    def test_bootstrap_installs_pi_and_finds_new_launcher(self):
        self.assert_success(self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes"))
        self.assertIn(["curl", "-fsSL", "https://pi.dev/install.sh"], self.calls())
        self.assertTrue((self.home / ".pi/agent/bin/pi").is_file())
        self.assert_success(self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes"))
        self.assertEqual(self.calls().count(["curl", "-fsSL", "https://pi.dev/install.sh"]), 1)

    def test_bootstrap_keeps_existing_pi(self):
        (self.bin / "pi").symlink_to(self.bin / "fake")
        self.assert_success(self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes"))
        self.assertIn(["pi", "--version"], self.calls())
        self.assertFalse(any(c[0] == "curl" for c in self.calls()))

    def test_bootstrap_stops_on_pi_download_install_or_validation_failure(self):
        for setting, code in (("FAIL_CURL", 22), ("FAIL_PI_INSTALL", 17),
                              ("MISSING_PI_AFTER_INSTALL", 127), ("FAIL_PI_VERSION", 8)):
            with self.subTest(setting=setting):
                result = self.bootstrap(DOTFILES_BOOTSTRAP_CONFIRM="yes", **{setting: str(code)})
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertFalse((self.home / ".tmux").exists())

    def test_zsh_checks_account_setting_not_inherited_shell(self):
        self.assert_success(self.run_script("scripts/install_zsh.sh", LOGIN_SHELL="/usr/bin/zsh", SHELL="/bin/bash", DOTFILES_CHANGE_SHELL="yes"))
        self.assertFalse(any(c[0] == "chsh" for c in self.calls()))

    def test_zsh_requires_consent_then_uses_quoted_resolved_path(self):
        self.assert_success(self.run_script("scripts/install_zsh.sh"))
        self.assertFalse(any(c[0] == "chsh" for c in self.calls()))
        self.assert_success(self.run_script("scripts/install_zsh.sh", DOTFILES_CHANGE_SHELL="yes"))
        self.assertIn(["chsh", "-s", str(self.bin / "zsh")], self.calls())

    def test_zsh_package_failure_does_not_change_shell(self):
        result = self.run_script("scripts/install_zsh.sh", FAIL_PACMAN="7", DOTFILES_CHANGE_SHELL="yes")
        self.assertEqual(result.returncode, 7)
        self.assertFalse(any(c[0] == "chsh" for c in self.calls()))

    def test_sudoers_install_validate_repeat_and_permissions(self):
        for _ in range(2):
            self.assert_success(self.run_script("scripts/enable_pwfeedback.sh"))
        target = self.root / "etc/sudoers.d/pwfeedback"
        self.assertEqual(target.read_text(), "Defaults pwfeedback\n")
        self.assertEqual(target.stat().st_mode & 0o777, 0o440)
        self.assertEqual(list(target.parent.iterdir()), [target])
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_sudoers_refuses_conflicting_existing_dropin(self):
        target = self.root / "etc/sudoers.d/pwfeedback"
        target.parent.mkdir(parents=True)
        target.write_text("# user settings\nDefaults !pwfeedback\n")
        result = self.run_script("scripts/enable_pwfeedback.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("!pwfeedback", target.read_text())
        self.assertFalse(any(c[:2] == ["sudo", "install"] for c in self.calls()))

    def test_sudoers_validation_failure_prevents_installation(self):
        result = self.run_script("scripts/enable_pwfeedback.sh", FAIL_VISUDO="3")
        self.assertEqual(result.returncode, 3)
        self.assertFalse((self.root / "etc").exists())
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_sudoers_symlink_is_not_followed(self):
        target = self.root / "etc/sudoers.d/pwfeedback"
        target.parent.mkdir(parents=True)
        other = self.root / "custom-sudoers"
        other.write_text("Defaults pwfeedback\n")
        target.symlink_to(other)
        result = self.run_script("scripts/enable_pwfeedback.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(target.is_symlink())
        self.assertEqual(other.read_text(), "Defaults pwfeedback\n")

    def test_sudoers_staged_validation_failure_cleans_up(self):
        result = self.run_script("scripts/enable_pwfeedback.sh", FAIL_VISUDO_STAGE="yes")
        self.assertEqual(result.returncode, 4)
        self.assertEqual(list((self.root / "etc/sudoers.d").iterdir()), [])
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_sudoers_concurrent_edit_not_overwritten(self):
        result = self.run_script("scripts/enable_pwfeedback.sh", SUDOERS_RACE="yes")
        self.assertNotEqual(result.returncode, 0)
        target = self.root / "etc/sudoers.d/pwfeedback"
        self.assertEqual(target.read_text(), "# concurrent edit\n")
        self.assertEqual(list(target.parent.iterdir()), [target])

    def test_templates_install_and_repeat_without_sudo(self):
        for _ in range(2):
            self.assert_success(self.run_script("scripts/setup_noctalia_templates.sh", ROOT))
        self.assertEqual(self.calls(), [])
        for relative in ("planner.toml", "templates/planner-colors.toml"):
            self.assertEqual((self.home / ".config/noctalia" / relative).read_bytes(),
                             (ROOT / "private_dot_config/noctalia" / relative).read_bytes())

    def test_templates_missing_source_writes_nothing(self):
        result = self.run_script("scripts/setup_noctalia_templates.sh", self.root / "missing")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.home / ".config").exists())

    def test_templates_symlink_is_preserved_not_followed(self):
        other = self.root / "custom-template"
        other.write_text("user edits")
        target = self.home / ".config/noctalia/planner.toml"
        target.parent.mkdir(parents=True)
        target.symlink_to(other)
        result = self.run_script("scripts/setup_noctalia_templates.sh", ROOT)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(target.is_symlink())
        self.assertEqual(other.read_text(), "user edits")

    def test_templates_conflict_preflight_preserves_all_files(self):
        target = self.home / ".config/noctalia/templates/planner-colors.toml"
        target.parent.mkdir(parents=True)
        target.write_text("user edits")
        result = self.run_script("scripts/setup_noctalia_templates.sh", ROOT)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(target.read_text(), "user edits")
        self.assertFalse((target.parent.parent / "planner.toml").exists())


@unittest.skipUnless(shutil.which("zsh"), "Zsh is needed for shell-startup tests")
class ShellStartupTests(unittest.TestCase):
    def test_fresh_home_optional_tools_and_paths(self):
        with tempfile.TemporaryDirectory(prefix="dotfiles-zsh-") as temp:
            home = Path(temp) / "home with spaces"
            home.mkdir()
            # An unavailable/partial plugin checkout must not produce a cascade
            # of 'command not found' errors or trigger network activity.
            (home / ".local/share/zinit/zinit.git").mkdir(parents=True)
            bin_dir = Path(temp) / "bin"
            bin_dir.mkdir()
            for command in ("mkdir", "mv"):
                (bin_dir / command).symlink_to(shutil.which(command))
            local_bin = home / ".local/bin"
            local_bin.mkdir()
            fastfetch = local_bin / "fastfetch"
            fastfetch.write_text("#!/bin/sh\nprintf 'LOCAL_FASTFETCH\\n'\n")
            fastfetch.chmod(0o755)
            result = subprocess.run(
                [shutil.which("zsh"), "-dfc",
                 'source "$1"; source "$1"; print -r -- "PATH_RESULT=$PATH"',
                 "test", str(ROOT / "dot_zshrc")],
                env={"HOME": str(home), "PATH": str(bin_dir), "TERM": "dumb",
                     "XDG_DATA_HOME": str(home / ".local/share"),
                     "XDG_CACHE_HOME": str(home / ".cache")},
                cwd=home, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertEqual(result.stdout.count("LOCAL_FASTFETCH"), 2)
            path = result.stdout.split("PATH_RESULT=", 1)[1].strip().split(":")
            self.assertEqual(len(path), len(set(path)))
            self.assertIn(str(home / ".cargo/bin"), path)
            self.assertIn(str(home / ".pi/agent/bin"), path)
            self.assertFalse(any(p.startswith(("/home/felix/", "/home/wadey/")) for p in path))


if __name__ == "__main__":
    unittest.main()
