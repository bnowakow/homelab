"""Exercise the LaunchAgent lifecycle without touching the actual GUI session."""
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile
import unittest


class AgentTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for directory in ("mac", "bin", "build/libs"):
            (self.root / directory).mkdir(parents=True)
        shutil.copy(Path(__file__).with_name("agent.sh"), self.root / "mac")
        (self.root / "build/libs/gck.jar").write_bytes(b"new")
        self.stub("launchctl", """
echo "$@" >> calls
case "$1" in
    print) test -e loaded && echo 'state = running' ;;
    bootout)
        test "$2" = --wait || exit 9
        test "$(cat run/gck.jar)" = old || exit 10
        test ! -f fail-stop || exit 11
        rm loaded ;;
    bootstrap)
        test ! -f loaded || exit 5
        test "$(cat run/gck.jar)" = new || exit 12
        touch loaded ;;
esac
""")
        self.stub("curl", 'test -f loaded && echo ready >> calls')

    def stub(self, name, script):
        path = self.root / "bin" / name
        path.write_text("#!/bin/bash\nset -eu\n" + script + "\n")
        path.chmod(0o700)

    def start(self):
        return subprocess.run(["bash", "mac/agent.sh", "start"], cwd=self.root,
                              env=dict(os.environ, PATH=str(self.root / "bin") + ":" + os.environ["PATH"]),
                              capture_output=True, text=True)

    def test_start_then_restart(self):
        result = self.start()
        self.assertEqual(result.returncode, 0, result.stderr)
        plist = plistlib.loads((self.root / "run/gck.plist").read_bytes())
        self.assertEqual(Path(plist["ProgramArguments"][-1]).resolve(), (self.root / "run/gck.jar").resolve())
        (self.root / "run/gck.jar").write_bytes(b"old")
        result = self.start()
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = (self.root / "calls").read_text()
        self.assertEqual(calls.count("bootout --wait"), 1)
        self.assertEqual(calls.count("ready"), 2)

    def test_failed_stop_keeps_previous_jar(self):
        (self.root / "run").mkdir()
        (self.root / "run/gck.jar").write_bytes(b"old")
        (self.root / "loaded").touch()
        (self.root / "fail-stop").touch()
        self.assertEqual(self.start().returncode, 11)
        self.assertEqual((self.root / "run/gck.jar").read_bytes(), b"old")
        self.assertNotIn("bootstrap", (self.root / "calls").read_text())
