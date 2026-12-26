"""3.0: what the packaging job asks of the window once a package is built, asked of the source before that.

`packaged_smoke.py` runs only on an extracted package, after more than an hour of tests: its exercise of the workspace
still read the folder panel's setting under the name it had with the classic workspace."""
import importlib
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QSettings  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from tone_relay.desktop import MainWindow  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CORES = ('build_lens_native', 'build_rays_native', 'build_color_native')


class NothingOfTheBuilder(unittest.TestCase):
    """The Apple-silicon package is built on the owner's own Mac: a compiled core must not carry his folder's name."""

    def test_a_mac_library_is_named_by_its_file_and_not_by_the_folder_it_was_built_in(self):
        with TemporaryDirectory() as folder, patch.object(sys, 'path', [str(ROOT / 'scripts'), *sys.path]):
            for name in CORES:
                module = importlib.import_module(name)
                commands = []
                with patch.object(module.sys, 'platform', 'darwin'), \
                        patch.object(module.subprocess, 'run', lambda command, **_: commands.append(command)):
                    if name == 'build_lens_native':
                        module.compile_one('lens_core', [], Path(folder))
                    elif name == 'build_color_native':
                        module.compile_core(Path(folder))
                    else:
                        module.compile_core()
                command, = commands
                own = command[command.index('-install_name') + 1]
                self.assertEqual(own, '@rpath/' + Path(command[command.index('-o') + 1]).name)

    def test_the_cores_built_here_do_not_hold_the_path_of_this_checkout(self):
        for folder in ('tone_relay/native', 'tone_relay/creative_rays/core/native'):
            for library in (ROOT / folder).iterdir():
                if library.suffix in ('.dylib', '.so', '.dll'):
                    self.assertNotIn(str(ROOT).encode(), library.read_bytes(), library.name)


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
