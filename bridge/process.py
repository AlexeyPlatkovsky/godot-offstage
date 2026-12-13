"""Process ownership for ordinary and private Win32 launches."""

import os
import subprocess
import uuid
from pathlib import Path

if os.name == "nt":
    import win32api
    import win32con
    import win32event
    import win32job
    import win32process
    import win32service


class ManagedProcess:
    def __init__(self, cmd, cwd):
        self.child = subprocess.Popen(
            cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def poll(self):
        return self.child.poll()

    def wait(self, timeout=None):
        return self.child.wait(timeout=timeout)

    def close(self):
        if self.poll() is None:
            self.child.kill()
            self.wait(5)


class WindowsProcess:
    """Assign a suspended process to a kill-on-close job before its first window."""

    def __init__(self, cmd, cwd, private):
        self.cmd = cmd
        self.code = None
        self.process = self.job = None
        name = "GodotBridge-" + uuid.uuid4().hex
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


def launch(cmd: list[str], cwd: Path, private: bool) -> ManagedProcess | WindowsProcess:
    if os.name == "nt":
        return WindowsProcess(cmd, cwd, private)
    if private:
        raise OSError("Private desktops require Windows. Use headless or explicitly select windowed.")
    return ManagedProcess(cmd, cwd)
