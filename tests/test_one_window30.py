"""3.0 (owner, 2026-12-26): a second start of the program brings the window of the first to the front and ends.
On Windows two clicks on the icon were two programs on one catalog; of two edits of a photo the one stored last
replaced the other."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from types import SimpleNamespace
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import QCoreApplication, QLockFile, Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

from tone_relay import one_window  # noqa: E402
from tone_relay.one_window import OneWindow  # noqa: E402

ROOT = str(Path(__file__).resolve().parents[1])
# A later start, as desktop.main makes it: prints whether it was the first, and whether the first one answered.
LATER = '''
import sys
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QCoreApplication
from tone_relay.one_window import OneWindow
app = QCoreApplication([])
one = OneWindow(sys.argv[2])
first = one.first()
wait, starting = map(float, sys.argv[3].split(','))
told = not first and one.tell(sys.argv[4:], wait=wait, starting=starting)
print('first' if first else 'told' if told else 'in its place' if one.lock.isLocked() else 'unanswered', flush=True)
'''
# A start that takes the lock and then hangs (it never listens), or is ended without a word.
HOLDER = '''
import sys, time
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QCoreApplication, QLockFile
app = QCoreApplication([])
if len(sys.argv) > 3:           # (it does not hang, it makes its window: that long nobody is answered)
    from tone_relay.one_window import OneWindow
    one = OneWindow(sys.argv[2])
    print('held' if one.first() else 'not held', flush=True)
    time.sleep(float(sys.argv[3]))
    from PySide6.QtCore import QTimer
    one.receive(lambda paths: QTimer.singleShot(3000, app.quit))        # (each of the later start's tries is answered)
    app.exec()
    one.release()
    sys.exit()
lock = QLockFile(sys.argv[2] + '/window.lock')
lock.setStaleLockTime(0)
print('held' if lock.tryLock(0) else 'not held', flush=True)
time.sleep(120)
'''


class Starts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        folder = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()

    def one(self, place=None):
        """A start of this process; let go on this thread when the test ends (not whenever Python collects it)."""
        one = OneWindow(place or self.folder)

        def end():
            one.release()
            one.deleteLater()
            self.app.processEvents()
        self.addCleanup(end)
        return one

    def later(self, *paths, wait=5., starting=0., meanwhile=None):
        """A later start in a process of its own; the events of this one go on meanwhile."""
        process = subprocess.Popen([sys.executable, '-X', 'faulthandler', '-c', LATER, ROOT, str(self.folder),
                                    f'{wait},{starting}', *paths],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace')
        end = monotonic() + 60
        while process.poll() is None and monotonic() < end:
            self.app.processEvents()
            if meanwhile is not None:
                meanwhile()
            sleep(.01)
        late = process.poll() is None
        if late:
            process.kill()
        said, errors = process.communicate()
        self.app.processEvents()
        if late or process.returncode or not said.strip():
            # (in one line, for the annotations of the workflow, which show the end of a failure)
            self.fail(f'the later start said {said.strip()!r} and ended with {process.returncode}'
                      f'{" after it was stopped at 60 s" if late else ""}: ' + ' | '.join(errors.split('\n')[-14:]))
        return said.strip()

    def holder(self, *slow):
        process = subprocess.Popen([sys.executable, '-c', HOLDER, ROOT, str(self.folder), *slow], stdout=subprocess.PIPE, text=True)
        self.addCleanup(process.stdout.close)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        self.assertEqual(process.stdout.readline().strip(), 'held')
        return process

    def test_a_later_start_tells_the_first_and_is_not_the_first(self):
        one = self.one()
        self.assertTrue(one.first())
        asked = []
        one.receive(asked.append)
        self.assertEqual(self.later(), 'told')
        self.assertEqual(asked, [[]])
        self.assertEqual(self.later('a photo.jpg', '相片.raf'), 'told')
        self.assertEqual(asked, [[], ['a photo.jpg', '相片.raf']])
        again = self.one()                                              # (in this very process too)
        self.assertFalse(again.first())

    def test_what_is_asked_before_the_window_is_there_waits_for_it(self):
        one = self.one()
        self.assertTrue(one.first())
        self.assertEqual(self.later('x.jpg'), 'told')                   # answered at once, kept
        asked = []
        one.receive(asked.append)
        self.assertEqual((asked, one.waiting), ([['x.jpg']], []))

    def test_after_the_first_has_ended_the_next_start_is_the_first(self):
        one = self.one()
        self.assertTrue(one.first())
        one.release()
        self.assertEqual(self.later(), 'first')

    def test_a_start_that_was_ended_without_a_word_does_not_keep_the_place(self):
        process = self.holder()
        self.assertFalse(self.one().first())
        process.kill()
        process.wait()
        one = self.one()
        self.assertTrue(one.first())                                    # (the lock of a process that is gone)
        asked = []
        one.receive(asked.append)
        self.assertEqual((self.later(), asked), ('told', [[]]))

    def test_one_that_hangs_does_not_lock_the_user_out(self):
        self.holder()
        began = monotonic()
        self.assertEqual(self.later(wait=1.), 'unanswered')             # desktop.main goes on with this start then
        self.assertLess(monotonic() - began, 30)

    def test_the_running_program_is_known_by_its_process_id(self):
        """On Windows it may come to the front only when this start allows that, by its id. The name of the computer
        was taken for the id, the error was swallowed, and the window stayed behind the others (before that was
        swallowed too, every later start on Windows ended without a word)."""
        process = self.holder()
        self.assertEqual(self.one().running(), process.pid)
        with TemporaryDirectory(ignore_cleanup_errors=True) as elsewhere:
            self.assertEqual(self.one(elsewhere).running(), 0)

    def test_one_that_is_still_starting_is_waited_for(self):
        """A second click because nothing is to be seen yet: that was the way to two windows."""
        self.holder('3')
        self.assertEqual(self.later(wait=.5, starting=60.), 'told')

    def test_one_that_is_closing_is_waited_for_and_then_this_start_is_the_first(self):
        """It said that it would come forward, and did not: the later start had ended, and nothing was open."""
        one = self.one()
        self.assertTrue(one.first())
        asked, leaving, began = [], [], monotonic()
        one.receive(asked.append, lambda: leaving.append(1) or True)

        def end():
            if leaving and monotonic() - began > 3:         # (longer than a hanging one is waited for here)
                one.release()
        self.assertEqual(self.later('a.jpg', wait=.5, meanwhile=end), 'in its place')
        self.assertEqual(asked, [])

    def test_the_lock_of_a_killed_program_under_another_computer_name(self):
        """macOS gives the computer another name with the network: such a lock looked alive for ever, each start waited
        and then opened without any guard."""
        process = self.holder()
        text = (self.folder / 'window.lock').read_text(encoding='utf-8').split('\n')
        process.kill()
        process.wait()
        (self.folder / 'window.lock').write_text('\n'.join(text[:2] + ['another-name'] + ['0' * len(line) for line in text[3:]]),
                                                 encoding='utf-8', newline='\n')
        self.assertIn(self.later(wait=.5), ('first', 'in its place'))

    def test_without_a_way_to_answer_or_to_lock_nobody_is_kept_waiting(self):
        one = self.one()
        one.name = 'x' * 300                                # (too long for a socket: it cannot listen)
        self.assertTrue(one.first())
        self.assertFalse(one.lock.isLocked() and one.server is None)
        other = self.one()
        other.lock = SimpleNamespace(tryLock=lambda wait: False, unlock=lambda: None,
                                     error=lambda: QLockFile.LockError.PermissionError)
        self.assertTrue(other.first())

    def test_another_data_folder_is_another_program(self):
        one = self.one()
        self.assertTrue(one.first())
        with TemporaryDirectory(ignore_cleanup_errors=True) as elsewhere:
            other = self.one(elsewhere)
            self.assertNotEqual(other.name, one.name)
            self.assertTrue(other.first())
            other.release()


class Forward(unittest.TestCase):
    def test_the_window_comes_back_from_the_taskbar_with_the_files_that_exist(self):
        from PySide6.QtCore import QSettings
        import tone_relay.desktop as desktop
        app = QApplication.instance() or QApplication([])
        app.setQuitOnLastWindowClosed(False)
        with TemporaryDirectory(ignore_cleanup_errors=True) as name:
            folder = Path(name).resolve()
            photo = folder / 'a.jpg'
            photo.write_bytes(b'x')
            window = desktop.MainWindow(settings=QSettings(str(folder / 'p.ini'), QSettings.Format.IniFormat), data_dir=name)
            added = []
            window.add_files = added.append
            window.showMinimized()
            app.processEvents()
            self.assertTrue(window.windowState() & Qt.WindowState.WindowMinimized)
            one_window.come_forward(window, [str(photo), str(folder / 'gone.jpg'), '--demo'])
            app.processEvents()
            self.assertFalse(window.windowState() & Qt.WindowState.WindowMinimized)
            self.assertTrue(window.isVisible())
            self.assertEqual(added, [[str(photo)]])
            one_window.come_forward(window)                              # nothing to open: only the window
            self.assertEqual(len(added), 1)
            question = QDialog(window)
            question.setModal(True)
            question.show()
            one_window.come_forward(window, [str(photo)])                # it asks something: nothing changes behind that
            self.assertEqual(len(added), 1)
            question.close()
            question.deleteLater()
            window.warm_timer.stop()
            window.close()
            end = monotonic() + 60
            while window.isVisible() and monotonic() < end:
                app.processEvents()
                sleep(.004)
            one_window.come_forward(window, [str(photo)])                # a window that has closed stays closed
            self.assertEqual((len(added), window.isVisible()), (1, False))
            window.deleteLater()

    def test_the_program_asks_before_it_makes_its_window(self):
        source = (Path(ROOT) / 'tone_relay' / 'desktop.py').read_text(encoding='utf-8')
        main = source[source.index('\ndef main():'):]
        self.assertLess(main.index('one.first()'), main.index('window = MainWindow()'))
        self.assertLess(main.index('one.tell('), main.index('window = MainWindow()'))
        self.assertIn('if not check_dir:', main[:main.index('one.first()')])      # (the packaged start-up check: no)


if __name__ == '__main__':
    unittest.main()
