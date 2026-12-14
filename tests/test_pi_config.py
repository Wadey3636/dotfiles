"""Offline checks for the deliberately small, credential-free Pi configuration."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
PI = ROOT / "private_dot_pi/private_agent"
SKILLS = {
    "deep-research": [],
    "figcraft-design": ["color-system.md", "layering.md", "quality-checklist.md"],
    "rust-code": ["data-oriented-design.md", "style-and-api.md", "testing.md"],
    "skill-creator": [],
}


class PiConfigTests(unittest.TestCase):
    def test_only_reviewed_files_are_present(self):
        expected = {"private_settings.json", "private_models.json", "private_mcp.json.tmpl",
                    "private_themes/noctalia.json"}
        for skill, references in SKILLS.items():
            expected.add(f"private_skills/{skill}/SKILL.md")
            expected.update(f"private_skills/{skill}/references/{name}" for name in references)
        actual = {str(p.relative_to(PI)) for p in PI.rglob("*") if p.is_file()}
        self.assertEqual(actual, expected)
        self.assertFalse(any(p.is_symlink() for p in PI.rglob("*")))

    def test_no_obvious_secrets_or_machine_identifiers(self):
        # A regression guard, not a substitute for reviewing future additions.
        secret = re.compile(
            r"sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|"
            r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
            r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|"
            r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\."
        )
        for path in PI.rglob("*"):
            if not path.is_file():
                continue
            text = path.read_text()
            # Do not include possibly secret values in assertion output.
            self.assertFalse(bool(secret.search(text)), str(path.relative_to(PI)))
            for marker in ("/home/felix/", "deviceId", "lastChangelogVersion"):
                self.assertNotIn(marker, text, str(path.relative_to(PI)))

    def test_settings_are_preferences_and_package_declarations_only(self):
        settings = json.loads((PI / "private_settings.json").read_text())
        self.assertEqual(set(settings), {"theme", "packages", "extensions",
                                         "defaultProvider", "defaultModel"})
        self.assertEqual(settings["theme"], "noctalia")
        self.assertTrue(all(re.fullmatch(r"npm:(?:@[\w-]+/)?[\w-]+", p)
                            for p in settings["packages"]))
        self.assertEqual(settings["extensions"], ["-builtin:mcp"])
        self.assertEqual(json.loads((PI / "private_themes/noctalia.json").read_text())["name"],
                         settings["theme"])

    def test_models_use_only_local_endpoints_and_dummy_credentials(self):
        models = json.loads((PI / "private_models.json").read_text())
        self.assertEqual(set(models), {"providers"})
        self.assertEqual(set(models["providers"]), {"lmstudio", "llama-swap"})
        for provider in models["providers"].values():
            url = urlsplit(provider["baseUrl"])
            self.assertEqual(url.hostname, "localhost")
            self.assertFalse(url.username or url.password or url.query or url.fragment)
            self.assertEqual(provider["apiKey"], "not-needed")
            self.assertEqual(set(provider), {"baseUrl", "api", "apiKey", "models"})
            for model in provider["models"]:
                self.assertLessEqual(set(model), {"id", "name", "input", "contextWindow"})

    def test_git_ignores_unreviewed_pi_state(self):
        candidates = [
            "private_dot_pi/private_agent/private_auth.json",
            "private_dot_pi/private_agent/auth.json",
            "private_dot_pi/private_agent/private_mcp-auth.json",
            "private_dot_pi/private_agent/private_models-store.json",
            "private_dot_pi/private_agent/private_sessions/example.jsonl",
            "dot_pi/agent/auth.json",
        ]
        result = subprocess.run(["git", "check-ignore", "--", *candidates], cwd=ROOT,
                                capture_output=True, text=True, check=True)
        self.assertEqual(set(result.stdout.splitlines()), set(candidates))

    @unittest.skipUnless(shutil.which("chezmoi"), "chezmoi is needed to test rendering")
    def test_scratch_apply_preserves_unmanaged_credentials(self):
        with tempfile.TemporaryDirectory(prefix="dotfiles-pi-") as temp:
            # Spaces and quotes must survive MCP JSON template rendering.
            home = Path(temp) / 'home with spaces and "quotes"'
            agent = home / ".pi/agent"
            agent.mkdir(parents=True)
            preserved = {"auth.json": '{"test-only":"leave-me-alone"}\n',
                         "models-store.json": '{}\n', "sessions/test.jsonl": '{}\n'}
            for name, content in preserved.items():
                path = agent / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
            command = [shutil.which("chezmoi"), "--config", "/dev/null", "--config-format", "toml",
                       "--source", str(ROOT), "--destination", str(home),
                       "--cache", str(Path(temp) / "cache"),
                       "--persistent-state", str(Path(temp) / "state.boltdb")]
            for action in ("apply", "verify"):
                result = subprocess.run(command + [action, "--exclude", "scripts", str(home / ".pi")],
                                        env=dict(os.environ, HOME=str(home)),
                                        capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
            for name, content in preserved.items():
                self.assertEqual((agent / name).read_text(), content)
            mcp = json.loads((agent / "mcp.json").read_text())
            self.assertEqual(set(mcp), {"mcpServers"})
            servers = mcp["mcpServers"]
            self.assertEqual(set(servers), {"figcraft", "planner"})
            self.assertEqual(servers["figcraft"]["command"], str(home / ".local/bin/figcraft-cli"))
            self.assertEqual(servers["planner"]["command"],
                             str(home / "Projects/planner/target/release/planner"))
            for server in servers.values():
                self.assertEqual(set(server), {"command", "args", "description"})
            for name in ("settings.json", "models.json", "themes/noctalia.json"):
                json.loads((agent / name).read_text())
            self.assertEqual((home / ".pi").stat().st_mode & 0o777, 0o700)
            self.assertEqual((agent / "settings.json").stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
