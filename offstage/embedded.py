"""The editor's end of Godot's embedded mode, which renders on macOS without a window.

The Godot editor for macOS hosts a running game inside its own window. The game process gets no window,
no Dock icon and never activates. It refuses to start without an editor, so this module answers in its place:
it accepts the debugger connection on a private Unix socket, sets the pixel scale and discards the rest.
"""

import os
from pathlib import Path
import socket
import struct
import tempfile
import threading

INT, STRING, ARRAY, BYTES = 2, 4, 28, 29  # Variant type numbers in Godot's binary serialization.
MAIN_THREAD = 1  # Godot drops a message for a thread it does not know.


def packet(command: str, payload: bytes) -> bytes:
    """Encode [command, thread, [PackedByteArray]] with the length prefix of the remote debugger."""

    def blob(kind, data):
        return struct.pack("<II", kind, len(data)) + data + b"\0" * (-len(data) % 4)

    body = struct.pack("<II", ARRAY, 3) + blob(STRING, command.encode()) + struct.pack("<Ii", INT, MAIN_THREAD)
    body += struct.pack("<II", ARRAY, 1) + blob(BYTES, payload)
    return struct.pack("<I", len(body)) + body


# Godot assumes a Retina display and halves the frame of a project that turns HiDPI off.
# Scale 1 makes --resolution mean pixels. Fields: scale, DPI, window scale, display, two EDR limits.
DISPLAY = packet("embed:ds_state", struct.pack("<fffIdd", 1, 72, 1, 0, 1, 1))


class EditorLink:
    def __init__(self):
        # macOS limits a socket path to 103 bytes, which its default temporary directory nearly fills.
        self.temp = tempfile.TemporaryDirectory(prefix="godot-link-", dir="/tmp")
        self.path = str(Path(self.temp.name) / "editor")
        self.closed = threading.Event()
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            self.server.bind(self.path)
            self.server.listen(1)
            self.server.settimeout(0.2)
            self.thread = threading.Thread(target=self._serve, daemon=True)
            self.thread.start()
        except BaseException:
            self.server.close()
            self.temp.cleanup()
            raise

    def flags(self) -> list[str]:
        # A script error must not stop the game: nobody can press Continue in this editor.
        # Nobody displays the layer, so vertical sync stays off. macOS still paces the frames, see docs/architecture.md.
        return ["--embedded", "--remote-debug", "unix://" + self.path, "--wid", "1",
                "--editor-pid", str(os.getpid()), "--ignore-error-breaks", "--skip-breakpoints",
                "--disable-vsync"]

    def _serve(self):
        while not self.closed.is_set():
            try:
                peer, _ = self.server.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            with peer:
                peer.settimeout(0.2)
                try:
                    peer.sendall(DISPLAY)
                    self._drain(peer)
                except OSError:
                    pass  # The game is gone. The session reports its exit code.

    def _drain(self, peer):
        while not self.closed.is_set():
            try:
                if not peer.recv(65536):
                    return
            except TimeoutError:
                continue

    def close(self):
        self.closed.set()
        self.thread.join(2)
        self.server.close()
        self.temp.cleanup()
