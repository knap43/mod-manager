"""The main window installs several dropped or selected archives one after another."""

from pathlib import Path

from modmanager.ui.main_window import MainWindow


class Window:
    """Just the queue methods of MainWindow, with installs and errors recorded instead of run."""

    install_archive = MainWindow.install_archive
    install_archives = MainWindow.install_archives
    _install_next = MainWindow._install_next
    _install_failed = MainWindow._install_failed

    def __init__(self):
        self.busy = False
        self._install_queue = []
        self.started = []
        self.errors = []

    def _install_one(self, source):
        self.started.append(source.name)

    def _task_failed(self, message):
        self.errors.append(message)


def test_archives_install_one_after_another():
    w = Window()
    w.install_archives([Path("a.7z"), Path("b.zip"), Path("c.rar")])
    assert w.started == ["a.7z"]
    w._install_next()  # a.7z installed (or its dialog was cancelled)
    assert w.started == ["a.7z", "b.zip"]
    w._install_failed("b.zip is broken")
    assert w.errors == ["b.zip is broken"]
    assert w.started == ["a.7z", "b.zip", "c.rar"]
    w._install_next()
    assert w.started == ["a.7z", "b.zip", "c.rar"]
    assert w._install_queue == []


def test_nothing_starts_while_busy():
    w = Window()
    w.busy = True
    w.install_archives([Path("a.7z")])
    assert w.started == [] and w._install_queue == []


def test_a_single_install_still_works_and_replaces_a_stale_queue():
    w = Window()
    w._install_queue = [Path("stale.7z")]
    w.install_archive(Path("new.7z"))
    assert w.started == ["new.7z"]
    w._install_next()
    assert w.started == ["new.7z"]
