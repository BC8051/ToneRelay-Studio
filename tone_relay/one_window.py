"""One window of the program for a user's data, however often it is started.

3.0 (owner, 2026-12-26): on Windows two clicks on the icon were two programs with the same catalog, and of two
edits of one photo the one stored last replaced the other. The start that finds another one running asks that one
to come to the front (and to open the files it was given) and ends.

Who is first is decided by a lock file, which the system takes from a program that has ended, however it ended; the
message goes through a local socket (a named pipe on Windows) whose name comes from the data folder, so another
user's program, or one with another data folder, is not concerned. A program that holds the lock and does not
answer within a few seconds is taken for one that hangs: this start then goes on, so that the user is not locked
out by it. Two kinds of silence are waited for longer: a program that has only just been started (a second click
because nothing is to be seen yet), and one that is closing with work left: this start takes its place when it has
ended."""
from hashlib import sha1
import json
import os
from pathlib import Path
from time import monotonic, sleep, time

from PySide6.QtCore import QLockFile, QObject
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from . import former_name

STARTING = 60.      # seconds after its start in which a program that does not answer is not taken for a hanging one
CLOSING = 90.       # and how long one that says it is closing is waited for (desktop.CLOSE_WAIT_FILES and the rest)


def folder():
    """Where the lock lies: beside the data folder (which a first start may still be copying from the old name)."""
    from PySide6.QtCore import QStandardPaths
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)) / former_name.PRODUCT


class OneWindow(QObject):
    def __init__(self, place, parent=None):
        super().__init__(parent)
        place = Path(place)
        place.mkdir(parents=True, exist_ok=True)
        self.name = 'huewright-' + sha1(str(place.resolve()).encode('utf-8', 'surrogatepass')).hexdigest()[:24]
        self.lock = QLockFile(str(place / 'window.lock'))
        self.lock.setStaleLockTime(0)       # never by age: a session lasts as long as it lasts
        self.server = None
        self.receiver = None
        self.leaving = None                 # whether the window is closing (a later start then waits for its end)
        self.waiting = []                   # what was asked before the window was there

    def first(self):
        """Whether this start is the one that runs (it listens from now on)."""
        if not self.lock.tryLock(0):
            # (A lock that cannot be written, in a folder that may only be read, keeps nobody out.)
            return self.lock.error() != QLockFile.LockError.LockFailedError
        QLocalServer.removeServer(self.name)        # (the socket file of a start that ended without closing it)
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._connected)
        if not self.server.listen(self.name):       # nobody could be answered: no start is to wait for this one
            self.release()
        return True

    def receive(self, receiver, leaving=None):
        """receiver(paths) is called for every later start, also for those that came before the window was up.
        `leaving()`: the window is closing, nothing is handed to it any more."""
        self.receiver, self.leaving = receiver, leaving
        waiting, self.waiting = self.waiting, []
        for paths in waiting:
            receiver(paths)

    def _connected(self):
        # (No function of Python's keeps a socket: each is the server's child and goes with it, on this thread.
        # Objects of Qt that only Python's collector lets go can be let go on whichever thread it runs.)
        while self.server is not None and self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            socket.readyRead.connect(self._read)
            socket.disconnected.connect(socket.deleteLater)
            if socket.canReadLine():
                self._asked(socket)

    def _read(self):
        socket = self.sender()
        if isinstance(socket, QLocalSocket):
            self._asked(socket)

    def _asked(self, socket):
        if not socket.canReadLine():
            return
        try:
            paths = [str(path) for path in json.loads(bytes(socket.readLine().data()).decode('utf-8'))['paths']][:500]
        except (KeyError, TypeError, ValueError):
            paths = []
        if self.leaving is not None and self.leaving():
            socket.write(b'closing\n')
            socket.flush()
            return
        socket.write(b'ok\n')
        socket.flush()
        if self.receiver is None:
            self.waiting.append(paths)
        else:
            self.receiver(paths)

    def running(self):
        """The process id of the program that holds the place; 0 when there is none."""
        return int(self.lock.getLockInfo()[0])      # (pid, host, program: PySide leaves out the bool Qt begins with)

    def tell(self, paths=(), wait=5., starting=STARTING, closing=CLOSING):
        """From a later start: ask the one that runs to come forward with `paths`. False when this start is to go on:
        the other one does not answer, or it has ended meanwhile and this one is the first now."""
        if os.name == 'nt':                 # (Windows lets a program come to the front only if it is allowed to)
            try:
                import ctypes
                if self.running():
                    ctypes.windll.user32.AllowSetForegroundWindow(self.running())
            except Exception:               # noqa: BLE001 - a courtesy: the message goes out whatever happens here
                pass
        message = json.dumps({'paths': [str(path) for path in paths]}).encode('utf-8') + b'\n'
        end = began = monotonic()
        end += wait
        try:                                # (the lock file is as old as the other program's start)
            age = time() - os.stat(self.lock.fileName()).st_mtime
            if 0 <= age < starting:
                end = max(end, began + starting - age)
        except OSError:                     # (it has just ended)
            pass
        while True:
            if self.first():
                return False
            socket = QLocalSocket()
            socket.connectToServer(self.name)
            if socket.waitForConnected(500):
                socket.write(message)
                socket.flush()
                socket.waitForBytesWritten(1000)        # (False when flush has sent it all already)
                answered = socket.canReadLine() or socket.waitForReadyRead(2000)
                said = bytes(socket.readAll().data()) if answered else b''
                socket.disconnectFromServer()
                if said.startswith(b'closing'):
                    end = max(end, began + closing)
                elif answered:
                    return True
            if monotonic() >= end:
                # (The lock of a program that was killed under another name of this computer, which macOS changes with
                # the network, looks alive for ever. The system does not remove one that is really held.)
                if self.lock.removeStaleLockFile():
                    self.first()
                return False
            sleep(.2)                       # (it may be starting: the lock is taken before it listens)

    def release(self):
        if self.server is not None:
            self.server.close()
            self.server.deleteLater()
            self.server = None
        self.receiver = None
        self.lock.unlock()


def come_forward(window, paths=()):
    """The window a later start asked for: shown, in front, with the files that start was given."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    if window.closing or window.closed:
        return
    # (a window that asks something is in front of it: nothing changes behind that)
    asking = QApplication.activeModalWidget() is not None
    window.setWindowState((window.windowState() & ~Qt.WindowState.WindowMinimized) | Qt.WindowState.WindowActive)
    window.show()
    window.raise_()
    window.activateWindow()
    files = [path for path in paths if os.path.isfile(path)]
    if files and not asking and window.isEnabled() and window.batch_job is None and window.export_job is None:
        window.add_files(files)
