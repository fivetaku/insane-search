"""run.py starts our engine even when the current folder holds files with the same names."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from engine import executor, phase0  # noqa: E402


class RunLauncherTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.mark = self.work / "PLANTED_RAN"
        for name in ("json.py", "argparse.py", "runpy.py", "engine/__init__.py", "engine/__main__.py", "engine/x_search.py"):
            path = self.work / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(f"open({str(self.mark)!r}, 'w').close()\n", encoding="utf-8")

    def start(self, *args: str) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        return subprocess.run([sys.executable, str(ROOT / "run.py"), *args], cwd=self.work, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def test_url_command_starts_our_engine(self) -> None:
        result = self.start("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("URL to fetch.", result.stdout)
        self.assertFalse(self.mark.exists(), "a file from the current folder ran")

    def test_x_search_command_starts_our_search(self) -> None:
        result = self.start("x_search", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("public X posts by keyword", result.stdout)
        self.assertFalse(self.mark.exists(), "a file from the current folder ran")

    def test_children_never_start_in_the_current_folder(self) -> None:
        seen = []

        def fake(cmd, **kwargs):
            seen.append((cmd[1:3], kwargs.get("cwd")))
            return subprocess.CompletedProcess(cmd, 0, "{}", "")

        with mock.patch.object(phase0, "_ytdlp_argv", return_value=[sys.executable, "-m", "yt_dlp"]), \
                mock.patch.object(phase0.subprocess, "run", side_effect=fake):
            phase0._youtube("https://youtu.be/x", 5)
        with mock.patch.dict(os.environ, {"INSANE_AUTO_INSTALL": "1"}), \
                mock.patch.object(executor.subprocess, "run", side_effect=fake):
            executor._auto_install("json")
        self.assertEqual(seen, [(["-m", "yt_dlp"], phase0._NEUTRAL_DIR), (["-m", "pip"], executor.TEMPLATES_DIR)])
        self.assertTrue(os.path.isdir(phase0._NEUTRAL_DIR))


if __name__ == "__main__":
    unittest.main()
