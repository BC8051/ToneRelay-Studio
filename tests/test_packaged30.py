"""3.0: what the packaging job asks of the window once a package is built, asked of the source before that.

`packaged_smoke.py` runs only on an extracted package, after more than an hour of tests: its exercise of the workspace
still read the folder panel's setting under the name it had with the classic workspace."""
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import unittest

import numpy as np
from PIL import Image

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QSettings  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from tone_relay.desktop import MainWindow  # noqa: E402


class PackagedExercise(unittest.TestCase):
    def test_the_packaged_exercise_of_the_workspace_holds_for_the_source(self):
        app = QApplication.instance() or QApplication([])
        app.setQuitOnLastWindowClosed(False)
        with TemporaryDirectory() as folder:
            root = Path(folder)
            photo = root / 'photo.png'
            ramp = np.linspace(20, 235, 440, dtype=np.uint8)
            Image.fromarray(np.dstack([np.tile(ramp, (300, 1))] * 3)).save(photo)
            settings = QSettings(str(root / 'preferences.ini'), QSettings.Format.IniFormat)
            window = MainWindow(settings=settings, data_dir=root / 'data')
            window.show()

            def wait(ready):
                end = monotonic() + 60
                while not ready():
                    self.assertLess(monotonic(), end, window.status.text())
                    app.processEvents()
                    sleep(.01)
            try:
                window.add_files([str(photo)])
                wait(lambda: window.current is not None and window.preview_pixels is not None
                     and window.last_preview == window.preview_revision and not window.preview_running)
                exercise = runpy.run_path(str(Path(__file__).resolve().parent / 'workspace23_smoke.py'))
                exercise['exercise_workspace'](app, window)
            finally:
                window.close()
                wait(lambda: not window.jobs and not window.isVisible())
                settings.sync()


if __name__ == '__main__':
    unittest.main()
