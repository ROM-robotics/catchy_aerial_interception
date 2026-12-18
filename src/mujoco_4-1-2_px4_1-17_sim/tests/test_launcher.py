"""Exercise launcher routing in an isolated layout without starting PX4 or sockets."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


LAUNCHER = Path(__file__).resolve().parents[1] / "rom_px4_mujoco_adapter/run_px4_sitl.sh"


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="adapter launcher ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.sim = self.root / "simulation"
        self.launcher = self.sim / "rom_px4_mujoco_adapter/run_px4_sitl.sh"
        self.launcher.parent.mkdir(parents=True)
        shutil.copyfile(LAUNCHER, self.launcher)
        self.calls = self.root / "calls.jsonl"
        interpreter = self.sim / ".venv/bin/python"
        interpreter.parent.mkdir(parents=True)
        interpreter.write_text(f"#!{sys.executable}\n" + '''
import json, os, sys
from pathlib import Path
with Path(os.environ["LAUNCHER_CALLS"]).open("a") as stream:
    stream.write(json.dumps(sys.argv[1:]) + "\\n")
if Path(sys.argv[1]).name == "sitl_transport.py":
    Path(os.environ["LAUNCHER_CALLS"] + ".viewer-env").write_text(json.dumps(os.environ.get("PYGLFW_LIBRARY_VARIANT")))
if sys.argv[1] == "-":
    sys.stdin.read()
elif Path(sys.argv[1]).name == "drone_adapter.py":
    Path(sys.argv[sys.argv.index("--px4-params") + 1]).write_text("PX4_PARAM_MAV_TYPE=2\\n")
''')
        interpreter.chmod(0o755)
        binary = self.root / "PX4/build/px4_sitl_default/bin/px4"
        binary.parent.mkdir(parents=True)
        binary.write_text(f"#!{sys.executable}\nimport time\ntime.sleep(60)\n")
        binary.chmod(0o755)
        self.env = {**os.environ, "PX4_DIRECTORY": str(self.root / "PX4"),
                    "PX4_RUN_DIRECTORY": str(self.root / "runtime"),
                    "LAUNCHER_CALLS": str(self.calls)}
        self.env.pop("PYTHON_BIN", None)

    def launch(self, *args):
        result = subprocess.run(["bash", str(self.launcher), *args], cwd=self.root,
                                env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return [json.loads(line) for line in self.calls.read_text().splitlines()]

    def test_default_uses_local_venv_and_bundled_catchy_config(self):
        calls = self.launch("--seconds", "1")
        for call in calls[1:]:
            self.assertEqual(call[call.index("--config") + 1], str(self.sim / "configs/catchy.json"))
        self.assertEqual(Path(calls[-1][0]).name, "sitl_transport.py")

    def test_viewer_uses_current_transport(self):
        calls = self.launch("--viewer")
        self.assertEqual(Path(calls[-1][0]).name, "sitl_transport.py")
        self.assertIn("--viewer", calls[-1])

    def test_linux_viewer_prefers_x11_and_keeps_explicit_override(self):
        self.env["DISPLAY"] = ":99"
        self.env["OSTYPE"] = "linux-gnu"
        self.env.pop("PYGLFW_LIBRARY_VARIANT", None)
        self.launch("--viewer")
        recorded = Path(str(self.calls) + ".viewer-env")
        self.assertEqual(json.loads(recorded.read_text()), "x11")
        self.env["PYGLFW_LIBRARY_VARIANT"] = "wayland"
        self.launch("--viewer")
        self.assertEqual(json.loads(recorded.read_text()), "wayland")

    def test_headless_keeps_backend_unset(self):
        self.env["DISPLAY"] = ":99"
        self.env.pop("PYGLFW_LIBRARY_VARIANT", None)
        self.launch("--seconds", "1")
        self.assertIsNone(json.loads(Path(str(self.calls) + ".viewer-env").read_text()))

    def test_relative_equals_paths_survive_px4_directory_change(self):
        calls = self.launch("--generic-hover-test", "--config=models/hex.json",
                            "--model=models/hex.xml", "--output-dir=flight results")
        self.assertIn(f"--config={self.root / 'models/hex.json'}", calls[-1])
        self.assertIn(f"--model={self.root / 'models/hex.xml'}", calls[-1])
        self.assertIn(f"--output-dir={self.root / 'flight results'}", calls[-1])
        self.assertEqual(Path(calls[-1][0]).name, "hover_test.py")

    def test_hover_defaults_output_to_isolated_runtime(self):
        calls = self.launch("--hover-test")
        self.assertEqual(calls[-1][calls[-1].index("--output-dir") + 1], str(self.root / "runtime"))

    def test_help_needs_no_px4_and_does_not_start_it(self):
        self.env["PX4_DIRECTORY"] = str(self.root / "missing PX4")
        calls = self.launch("--help")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][-1], "--help")
        self.assertFalse((self.root / "runtime").exists())

    def test_port_precheck_uses_ports_px4_binds_not_checker_port(self):
        source = LAUNCHER.read_text()
        self.assertIn("socket.SOCK_STREAM, 4560", source)
        self.assertIn("socket.SOCK_DGRAM, 18570", source)
        self.assertIn("socket.SOCK_DGRAM, 14580", source)
        # 14540 is PX4's offboard *remote* port; the trial checker listens
        # there, so treating it as a conflict makes every tmux trial fail.
        self.assertNotIn("socket.SOCK_DGRAM, 14540", source)


if __name__ == "__main__":
    unittest.main()
