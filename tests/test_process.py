"""Tests for the standalone process launcher."""

from __future__ import annotations

import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

from offstage.process import launch


class LaunchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cwd = Path.cwd()

    def test_wait_returns_exit_code(self) -> None:
        child = launch([sys.executable, "-c", "raise SystemExit(7)"], self.cwd, False)
        try:
            self.assertEqual(child.wait(timeout=10), 7)
            self.assertEqual(child.poll(), 7)
        finally:
            child.close()

    def test_wait_timeout_leaves_child_running_until_closed(self) -> None:
        child = launch([sys.executable, "-c", "import time; time.sleep(30)"], self.cwd, False)
        try:
            with self.assertRaises(subprocess.TimeoutExpired):
                child.wait(timeout=0.05)
            self.assertIsNone(child.poll())
        finally:
            child.close()
        self.assertIsNotNone(child.poll())

    def test_close_is_idempotent(self) -> None:
        child = launch([sys.executable, "-c", "import time; time.sleep(30)"], self.cwd, False)
        child.close()
        child.close()
        self.assertIsNotNone(child.poll())

    @unittest.skipUnless(sys.platform == "win32", "private desktop is Windows-only")
    def test_private_desktop_launches_child(self) -> None:
        probe = """
import ctypes as c
from ctypes import wintypes as w
user = c.WinDLL("user32")
user.GetThreadDesktop.restype = w.HANDLE
desk = user.GetThreadDesktop(c.windll.kernel32.GetCurrentThreadId())
value = c.create_unicode_buffer(256)
ok = user.GetUserObjectInformationW(w.HANDLE(desk), 2, value, c.sizeof(value), c.byref(w.DWORD()))
raise SystemExit(0 if ok and value.value.startswith("GodotOffstage-") else 9)
"""
        child = launch([sys.executable, "-c", probe], self.cwd, True)
        try:
            self.assertEqual(child.wait(timeout=10), 0)
        finally:
            child.close()

    @unittest.skipIf(sys.platform == "win32", "Windows uses a job object")
    def test_game_dies_with_a_killed_host(self) -> None:
        host_code = """
import sys, time
from pathlib import Path
from offstage.process import launch
game = launch([sys.executable, "-c", "import time; time.sleep(60)"], Path.cwd(), False)
print(game.child.pid, flush=True)
time.sleep(60)
"""
        root = Path(__file__).resolve().parents[1]
        with subprocess.Popen([sys.executable, "-c", host_code], cwd=root, stdout=subprocess.PIPE) as host:
            game = int(host.stdout.readline())
            os.kill(game, 0)
            host.kill()
        deadline = time.monotonic() + 10
        with self.assertRaises(ProcessLookupError):
            while time.monotonic() < deadline:
                os.kill(game, 0)
                time.sleep(0.05)

    @unittest.skipIf(sys.platform in ("win32", "darwin"), "platforms without a private mode")
    def test_private_desktop_has_no_fallback_on_other_platforms(self) -> None:
        with self.assertRaises(OSError):
            launch([sys.executable, "-c", "pass"], self.cwd, True)


if __name__ == "__main__":
    unittest.main()
