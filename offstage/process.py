"""Process ownership for ordinary and private launches."""

import os
import signal
import subprocess
import sys
import uuid
from pathlib import Path

if os.name == "nt":
    import win32api
    import win32con
    import win32event
    import win32job
    import win32process
    import win32service
else:
    from .embedded import EditorLink


# Runs beside the game. The pipe closes when the host dies, even from a hard kill.
GUARD = """
import os, signal, sys
sys.stdin.buffer.read()
try:
    os.killpg(int(sys.argv[1]), signal.SIGKILL)
except OSError:
    pass
"""


class PosixProcess:
    """Run the game in its own process group and stop the group together with the host."""

    def __init__(self, cmd, cwd, private=False):
        self.link = EditorLink() if private else None
        self.child = self.guard = None
        quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "start_new_session": True}
        try:
            if self.link is not None:
                cmd = [cmd[0], *self.link.flags(), *cmd[1:]]
            self.child = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, **quiet)
            self.guard = subprocess.Popen([sys.executable, "-I", "-S", "-c", GUARD, str(self.child.pid)],
                                          stdin=subprocess.PIPE, **quiet)
        except BaseException:
            self.close()
            raise

    def poll(self):
        return self.child.poll()

    def wait(self, timeout=None):
        return self.child.wait(timeout=timeout)

    def close(self):
        try:
            if self.child is not None and self.poll() is None:
                try:
                    os.killpg(self.child.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass  # It exited after the poll. macOS denies signals to a zombie's group.
                self.wait(5)
        finally:
            if self.guard is not None:
                self.guard.kill()
                self.guard.wait(5)
                self.guard.stdin.close()
                self.guard = None
            if self.link is not None:
                self.link.close()
                self.link = None


class WindowsProcess:
    """Assign a suspended process to a kill-on-close job before its first window."""

    def __init__(self, cmd, cwd, private):
        self.cmd = cmd
        self.code = None
        self.process = self.job = None
        name = "GodotOffstage-" + uuid.uuid4().hex
        rights = win32con.DESKTOP_CREATEWINDOW | win32con.DESKTOP_READOBJECTS | win32con.DESKTOP_WRITEOBJECTS
        self.desktop = win32service.CreateDesktop(name, 0, rights, None) if private else None
        self.closed = False
        try:
            self.job = win32job.CreateJobObject(None, name + "-job")
            info_type = win32job.JobObjectExtendedLimitInformation
            info = win32job.QueryInformationJobObject(self.job, info_type)
            info["BasicLimitInformation"]["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            win32job.SetInformationJobObject(self.job, info_type, info)
            # subprocess.STARTUPINFO.copy discards lpDesktop. Use CreateProcess directly.
            startup = win32process.STARTUPINFO()
            if private:
                startup.lpDesktop = name
            flags = subprocess.CREATE_NO_WINDOW | win32con.CREATE_SUSPENDED
            self.process, thread, _, _ = win32process.CreateProcess(
                cmd[0], subprocess.list2cmdline(cmd), None, None, False, flags, None, str(cwd), startup,
            )
            try:
                win32job.AssignProcessToJobObject(self.job, self.process)
                win32process.ResumeThread(thread)
            finally:
                thread.Close()
        except BaseException:
            self.close()
            raise

    def poll(self):
        if self.code is None and win32event.WaitForSingleObject(self.process, 0) == win32event.WAIT_OBJECT_0:
            self.code = win32process.GetExitCodeProcess(self.process)
        return self.code

    def wait(self, timeout=None):
        ms = win32event.INFINITE if timeout is None else max(0, int(timeout * 1000))
        if self.code is None and win32event.WaitForSingleObject(self.process, ms) == win32event.WAIT_TIMEOUT:
            raise subprocess.TimeoutExpired(self.cmd, timeout)
        return self.poll()

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            if self.process is not None and self.poll() is None:
                try:
                    win32api.TerminateProcess(self.process, 1)
                except win32api.error:
                    if self.poll() is None:
                        raise
                self.wait(5)
        finally:
            if self.job is not None:
                self.job.Close()
            if self.process is not None:
                self.process.Close()
            if self.desktop is not None:
                self.desktop.CloseDesktop()
                self.desktop = None


def launch(cmd: list[str], cwd: Path, private: bool) -> "PosixProcess | WindowsProcess":
    if os.name == "nt":
        return WindowsProcess(cmd, cwd, private)
    if private and sys.platform != "darwin":
        raise OSError("Private mode requires Windows or macOS. Use headless or explicitly select windowed.")
    return PosixProcess(cmd, cwd, private)
