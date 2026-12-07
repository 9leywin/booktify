"""Снять реальные виджеты Qt с одной и той же книгой, не читая настройки пользователя."""
from __future__ import annotations

import argparse
import os
import sys
from uuid import uuid4
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
if os.name == 'nt':
    os.environ.setdefault('QT_QPA_FONTDIR', str(Path(os.environ['WINDIR']) / 'Fonts'))
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication
from bt.config import Settings
from bt.gui.app import MainWindow, SettingsDialog
from bt.gui.worker import RunOutcome
from bt.importers import import_book


def render(out: Path, size: tuple[int, int]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    source = ROOT / 'demo' / 'sam_en_ch1.fb2'
    book = import_book(str(source))
    settings = Settings(theme_mode='light', recent=[str(source)])
    w = MainWindow(settings)
    w.resize(*size)
    w.show()

    def shot(name, widget=w):
        app.processEvents()
        if not widget.grab().save(str(out / (name + '.png'))):
            raise OSError(name)

    w.show_home()
    shot('1-home-recents')
    w.home.set_recents([])
    shot('1-home')
    w.current_path = str(source)
    w._book_loaded(book)
    shot('2-book')
    w.progress_page.start(book.meta.title)
    w.progress_page.set_phase('translate')
    w.progress_page.update_progress(37, 149, 12, 14 * 60)
    w.show_progress()
    shot('3-progress')
    w.outcome = RunOutcome(path=r'C:\Книги\Готовые\sam_en_ch1 (RU).epub', seconds=2520,
                           chunks=149, cached=3, failed=0, applied=41)
    w.done_page.set_outcome(w.outcome)
    w.show_done()
    shot('4-done')

    def settings_shot(name):
        # В снимок не должен попадать путь реального профиля Windows.
        with patch('bt.gui.app.config_dir', return_value=r'C:\Booktify\settings'), \
                patch('bt.diagnostics.integrity_level', return_value='medium'):
            dialog = SettingsDialog(settings, w)
        dialog.show()
        shot(name, dialog)
        dialog.close()

    settings_shot('6-settings')
    w.settings.theme_mode = 'dark'
    w.apply_theme()
    w.show_home()
    shot('1-home-dark')
    w.show_book()
    shot('2-book-dark')
    settings_shot('6-settings-dark')
    w.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'demo' / 'gui')
    parser.add_argument('--size', default='1120x640')
    args = parser.parse_args()
    width, height = (int(s) for s in args.size.split('x'))
    scratch = ROOT / '.testtmp' / ('shots-' + uuid4().hex)
    scratch.mkdir(parents=True)
    with patch.dict(os.environ, {'BT_CONFIG_DIR': str(scratch)}), \
            patch('bt.config._legacy_dirs', return_value=[]):
        render(args.out, (width, height))
