import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path


class InstallSmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo_root = Path(__file__).resolve().parents[1]
        cls.install_shells = ["sh"]
        dash = shutil.which("dash")
        if dash:
            cls.install_shells.append(dash)

    def _run_install(self, env: dict) -> subprocess.CompletedProcess:
        last_result = None
        for shell in self.install_shells:
            with self.subTest(shell=shell):
                last_result = subprocess.run(
                    [shell, "scripts/install.sh"],
                    cwd=self.repo_root,
                    env=env,
                    text=True,
                    capture_output=True,
                    check=False,
                )
                self.assertNotEqual(
                    0,
                    last_result.returncode,
                    msg=last_result.stderr or last_result.stdout,
                )
                self.assertIn(
                    "No interactive terminal detected.",
                    last_result.stdout,
                )
                self.assertIn(
                    "Please run install again in an interactive terminal.",
                    last_result.stdout,
                )
        return last_result

    def test_install_fails_without_interactive_terminal_even_with_existing_config(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            home_dir = root / "home"
            fake_bin = root / "fake-bin"
            home_dir.mkdir(parents=True, exist_ok=True)
            fake_bin.mkdir(parents=True, exist_ok=True)

            self._create_mock_curl(fake_bin / "curl")

            env = os.environ.copy()
            env["HOME"] = str(home_dir)
            env["USERPROFILE"] = str(home_dir)
            env["DSVC_TEST_REPO_ROOT"] = str(self.repo_root)
            env["PATH"] = f"{fake_bin}:{env.get('PATH', '')}"
            config_file = home_dir / ".dsv_client" / "config.json"
            config_file.parent.mkdir(parents=True, exist_ok=True)
            config_file.write_text(
                json.dumps({"base_url": "http://127.0.0.1:8080", "username": "test-user"}, indent=2) + "\n",
                encoding="utf-8",
            )

            self._run_install(env)

    def test_install_fails_without_interactive_terminal_no_existing_config(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            home_dir = root / "home"
            fake_bin = root / "fake-bin"
            home_dir.mkdir(parents=True, exist_ok=True)
            fake_bin.mkdir(parents=True, exist_ok=True)

            self._create_mock_curl(fake_bin / "curl")

            env = os.environ.copy()
            env["HOME"] = str(home_dir)
            env["USERPROFILE"] = str(home_dir)
            env["DSVC_TEST_REPO_ROOT"] = str(self.repo_root)
            env["PATH"] = f"{fake_bin}:{env.get('PATH', '')}"

            self._run_install(env)

    def test_install_adds_local_bin_to_zshrc_when_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            home_dir = Path(temp_dir) / "home"
            home_dir.mkdir(parents=True, exist_ok=True)

            env = os.environ.copy()
            env["HOME"] = str(home_dir)
            env["SHELL"] = "/bin/zsh"
            env["DSVC_INSTALL_PATH_TEST"] = "1"
            env["PATH"] = "/usr/bin:/bin"

            result = subprocess.run(
                ["sh", "scripts/install.sh"],
                cwd=self.repo_root,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(0, result.returncode, msg=result.stderr or result.stdout)
            zshrc = home_dir / ".zshrc"
            self.assertTrue(zshrc.is_file())
            contents = zshrc.read_text(encoding="utf-8")
            self.assertIn("# Added by dsvc installer", contents)
            self.assertIn('export PATH="$HOME/.local/bin:$PATH"', contents)
            self.assertIn("Added", result.stdout)
            self.assertIn(".zshrc", result.stdout)

    def test_install_skips_duplicate_path_entry_in_zshrc(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            home_dir = Path(temp_dir) / "home"
            home_dir.mkdir(parents=True, exist_ok=True)
            zshrc = home_dir / ".zshrc"
            zshrc.write_text(
                '# Added by dsvc installer\nexport PATH="$HOME/.local/bin:$PATH"\n',
                encoding="utf-8",
            )

            env = os.environ.copy()
            env["HOME"] = str(home_dir)
            env["SHELL"] = "/bin/zsh"
            env["DSVC_INSTALL_PATH_TEST"] = "1"
            env["PATH"] = "/usr/bin:/bin"

            result = subprocess.run(
                ["sh", "scripts/install.sh"],
                cwd=self.repo_root,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(0, result.returncode, msg=result.stderr or result.stdout)
            self.assertEqual(1, zshrc.read_text(encoding="utf-8").count("Added by dsvc installer"))
            self.assertNotIn("Added /home", result.stdout)

    @staticmethod
    def _create_mock_curl(path: Path) -> None:
        script = """#!/bin/sh
set -eu

output=""
url=""
while [ $# -gt 0 ]; do
  case "$1" in
    -o)
      output="$2"
      shift 2
      ;;
    -*)
      shift
      ;;
    *)
      url="$1"
      shift
      ;;
  esac
done

if [ -z "$output" ] || [ -z "$url" ]; then
  echo "mock curl: missing output or url" >&2
  exit 1
fi

file_name="${url##*/}"
src="${DSVC_TEST_REPO_ROOT}/${file_name}"

if [ ! -f "$src" ]; then
  echo "mock curl: source file not found: $src" >&2
  exit 1
fi

cp "$src" "$output"
"""
        path.write_text(script, encoding="utf-8")
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IXUSR)


if __name__ == "__main__":
    unittest.main()
