"""Установщик Booktify.

Собран PyInstaller'ом в один `BooktifySetup.exe`: внутри лежит папка с готовым
приложением. Умеет ставить в выбранную папку, делать ярлыки, регистрировать
удаление и запускать приложение. Есть тихий режим для проверки:

    BooktifySetup.exe --silent --target C:\\path\\to\\install
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import winreg

from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

APP_NAME = "Booktify"
from bt import __version__ as APP_VERSION
APP_EXE = "Booktify.exe"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Booktify"


class InstalledApp:
    def __init__(self, path: str, version: str = "", from_registry: bool = False):
        self.path = path
        self.version = version
        self.from_registry = from_registry


def read_installed() -> InstalledApp | None:
    """Ищет предыдущую установку: сначала в реестре, потом по папке по умолчанию."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
            path, _ = winreg.QueryValueEx(key, "InstallLocation")
            try:
                version, _ = winreg.QueryValueEx(key, "DisplayVersion")
            except OSError:
                version = ""
            if path and os.path.isdir(path):
                return InstalledApp(path, version, True)
    except OSError:
        pass

    default = default_target()
    if os.path.exists(os.path.join(default, APP_EXE)):
        return InstalledApp(default, "", False)
    return None


def app_is_running() -> bool:
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {APP_EXE}", "/NH"],
            capture_output=True, text=True, timeout=15,
        )
        return APP_EXE.lower() in (result.stdout or "").lower()
    except Exception:
        return False


def close_running_app() -> bool:
    try:
        subprocess.run(["taskkill", "/IM", APP_EXE, "/F"], capture_output=True, timeout=20)
        return True
    except Exception:
        return False



def resource(*parts: str) -> str:
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, *parts)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), *parts)


def default_target() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Programs", APP_NAME)


def payload_dir() -> str:
    """Папка с приложением: внутри установщика или рядом при запуске из исходников."""
    override = os.environ.get("BT_PAYLOAD")
    if override and os.path.isdir(override):
        return override
    internal = resource("payload")
    if os.path.isdir(internal):
        return internal
    for candidate in ("dist-next/Booktify", "dist/Booktify"):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), candidate)
        if os.path.isdir(path):
            return path
    return internal


def _powershell(script: str) -> bool:
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True,
            timeout=60,
        )
        return result.returncode == 0
    except Exception:
        return False


def make_shortcut(link_path: str, target_exe: str) -> bool:
    os.makedirs(os.path.dirname(link_path), exist_ok=True)
    script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$s = $ws.CreateShortcut('{link_path}'); "
        f"$s.TargetPath = '{target_exe}'; "
        f"$s.WorkingDirectory = '{os.path.dirname(target_exe)}'; "
        f"$s.IconLocation = '{target_exe},0'; "
        "$s.Save()"
    )
    return _powershell(script)


def write_uninstaller(target: str) -> str:
    path = os.path.join(target, "uninstall.ps1")
    content = f"""$ErrorActionPreference = 'SilentlyContinue'
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Remove-Item "$env:APPDATA\\Microsoft\\Windows\\Start Menu\\Programs\\{APP_NAME}.lnk" -Force
Remove-Item "$env:USERPROFILE\\Desktop\\{APP_NAME}.lnk" -Force
Remove-Item 'HKCU:\\{UNINSTALL_KEY}' -Recurse -Force
Start-Process powershell -ArgumentList '-NoProfile','-Command',"Start-Sleep -Seconds 2; Remove-Item -LiteralPath '$dir' -Recurse -Force"
"""
    with open(path, "w", encoding="utf-8-sig") as fh:
        fh.write(content)
    return path


def register_uninstall(target: str, uninstaller: str, version: str = APP_VERSION) -> None:
    exe = os.path.join(target, APP_EXE)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
        winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, version)
        winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, "Booktify")
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, target)
        winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, exe)
        winreg.SetValueEx(
            key, "UninstallString", 0, winreg.REG_SZ,
            f'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "{uninstaller}"',
        )
        winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)


def install(target: str, desktop_shortcut: bool, progress=None) -> None:
    source = payload_dir()
    if not os.path.isdir(source):
        raise RuntimeError("в установщике нет файлов приложения")

    if app_is_running():
        close_running_app()
        import time

        time.sleep(1.0)

    os.makedirs(target, exist_ok=True)

    # Старую _internal отодвигаем: если копирование сорвётся, вернём на место.
    internal = os.path.join(target, "_internal")
    backup = internal + ".old"
    if os.path.isdir(backup):
        shutil.rmtree(backup, ignore_errors=True)
    moved_away = False
    if os.path.isdir(internal):
        try:
            os.replace(internal, backup)
            moved_away = True
        except OSError:
            shutil.rmtree(internal, ignore_errors=True)

    files: list[tuple[str, str]] = []
    for root, _dirs, names in os.walk(source):
        for name in names:
            src = os.path.join(root, name)
            rel = os.path.relpath(src, source)
            files.append((src, os.path.join(target, rel)))

    total = max(1, len(files))
    try:
        for index, (src, dst) in enumerate(files, start=1):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            if progress:
                progress(index, total)
    except Exception:
        if moved_away:
            shutil.rmtree(internal, ignore_errors=True)
            os.replace(backup, internal)
        raise
    else:
        shutil.rmtree(backup, ignore_errors=True)

    exe = os.path.join(target, APP_EXE)
    if not os.path.exists(exe):
        raise RuntimeError("после установки не найден Booktify.exe")

    uninstaller = write_uninstaller(target)

    start_menu = os.path.join(
        os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs"
    )
    make_shortcut(os.path.join(start_menu, f"{APP_NAME}.lnk"), exe)
    if desktop_shortcut:
        desktop = os.path.join(os.environ.get("USERPROFILE", ""), "Desktop")
        make_shortcut(os.path.join(desktop, f"{APP_NAME}.lnk"), exe)

    try:
        register_uninstall(target, uninstaller, APP_VERSION)
    except OSError:
        # Нет прав на HKCU — установка всё равно рабочая.
        pass


class InstallThread(QThread):
    progress = Signal(int, int)
    finished_ok = Signal()
    failed = Signal(str)

    def __init__(self, target: str, desktop: bool):
        super().__init__()
        self.target = target
        self.desktop = desktop

    def run(self) -> None:
        try:
            install(self.target, self.desktop, self.progress.emit)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))
            return
        self.finished_ok.emit()


class SetupWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.installed = read_installed()
        self.is_update = self.installed is not None

        self.setWindowTitle(
            f"Обновление {APP_NAME}" if self.is_update else f"Установка {APP_NAME}"
        )
        self.setWindowIcon(QIcon(resource("assets", "icon.png")))
        self.setMinimumWidth(560)
        self._thread: InstallThread | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        title = QLabel(APP_NAME)
        title.setObjectName("H1")
        layout.addWidget(title)

        if self.is_update:
            old = self.installed.version or "неизвестна"
            subtitle_text = f"Обновление: {old} → {APP_VERSION}. Все настройки сохранятся."
        else:
            subtitle_text = "Переводчик книг с английского на русский"
        subtitle = QLabel(subtitle_text)
        subtitle.setObjectName("Subtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        layout.addSpacing(8)
        layout.addWidget(QLabel("Куда установить"))
        row = QHBoxLayout()
        start_path = self.installed.path if self.installed else default_target()
        self.path = QLineEdit(start_path)
        row.addWidget(self.path, stretch=1)
        browse = QPushButton("Выбрать…")
        browse.clicked.connect(self._browse)
        row.addWidget(browse)
        layout.addLayout(row)

        self.desktop = QCheckBox("Создать ярлык на рабочем столе")
        self.desktop.setChecked(not self.is_update)
        layout.addWidget(self.desktop)

        self.status = QLabel("")
        self.status.setObjectName("Stat")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setVisible(False)
        layout.addWidget(self.bar)

        buttons = QHBoxLayout()
        buttons.addStretch()
        self.close_button = QPushButton("Отмена")
        self.close_button.clicked.connect(self.close)
        buttons.addWidget(self.close_button)
        self.install_button = QPushButton("Обновить" if self.is_update else "Установить")
        self.install_button.setObjectName("Primary")
        self.install_button.clicked.connect(self._install)
        buttons.addWidget(self.install_button)
        layout.addLayout(buttons)

    def _browse(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Куда установить", self.path.text())
        if path:
            self.path.setText(os.path.join(path, APP_NAME))

    def _install(self) -> None:
        target = self.path.text().strip()
        if not target:
            QMessageBox.warning(self, "Нужна папка", "Выбери папку для установки.")
            return
        if app_is_running():
            answer = QMessageBox.question(
                self,
                "Booktify запущен",
                "Чтобы обновить файлы, приложение нужно закрыть. Закрыть и продолжить?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
        self.install_button.setEnabled(False)
        self.bar.setVisible(True)
        self.status.setText("Копируем файлы…")

        self._thread = InstallThread(target, self.desktop.isChecked())
        self._thread.progress.connect(self._on_progress)
        self._thread.finished_ok.connect(self._done)
        self._thread.failed.connect(self._failed)
        self._thread.start()

    def _on_progress(self, done: int, total: int) -> None:
        self.bar.setMaximum(total)
        self.bar.setValue(done)

    def _done(self) -> None:
        action = "обновлён до" if self.is_update else "установлен"
        self.status.setText(f"Готово. Booktify {action} {APP_VERSION}.")
        self.bar.setValue(self.bar.maximum())
        self.install_button.setText("Запустить Booktify")
        self.install_button.setEnabled(True)
        try:
            self.install_button.clicked.disconnect()
        except RuntimeError:
            pass
        exe = os.path.join(self.path.text().strip(), APP_EXE)
        self.install_button.clicked.connect(lambda: subprocess.Popen([exe]))
        self.close_button.setText("Закрыть")

    def _failed(self, message: str) -> None:
        self.install_button.setEnabled(True)
        self.bar.setVisible(False)
        self.status.setText("")
        hint = ""
        if "Booktify.exe" in message or "Permission" in message:
            hint = "\n\nЗакрой Booktify и попробуй ещё раз."
        QMessageBox.critical(self, "Установка не удалась", message + hint)


def silent_install(target: str, desktop: bool) -> int:
    existed = os.path.exists(os.path.join(target, APP_EXE))
    try:
        install(target, desktop)
    except Exception as exc:  # noqa: BLE001
        print(f"install failed: {exc}", file=sys.stderr)
        return 1
    action = "updated" if existed else "installed"
    print(f"{action}: {target} ({APP_VERSION})")
    return 0


SETUP_QSS = """
* { font-family: "Segoe UI", sans-serif; font-size: 15px; color: #262520; }
QWidget { background: #EEEAE2; }
QLabel#H1 { font-size: 30px; font-weight: 600; }
QLabel#Subtitle { color: #5B574D; }
QLabel#Stat { color: #5B574D; }
QLineEdit { background: #F5F2EB; border: 1px solid #B9B2A5; border-top-color: #837B6B;
    border-bottom-color: #FFFCF5; border-radius: 5px; padding: 8px 10px; }
QPushButton { background: #F5F2EB; border: 1px solid #837B6B; border-top-color: #FFFCF5;
    border-bottom-width: 3px; border-radius: 6px; padding: 8px 16px; }
QPushButton:hover { background: #FFFCF5; }
QPushButton#Primary { background: #C44221; color: #FFFFFF; border: 1px solid #78331F;
    border-top: 2px solid #E4825D; border-bottom-width: 3px; border-radius: 7px;
    padding: 11px 24px; font-weight: 600; }
QPushButton#Primary:hover { background: #AC361C; }
QProgressBar { background: #CDD0AE; border: 1px solid #96987F; border-radius: 4px; height: 10px; }
QProgressBar::chunk { background: #292C1E; border-radius: 3px; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 4px; border: 1px solid #837B6B;
    background: #F5F2EB; }
QCheckBox::indicator:checked { background: #C44221; border-color: #78331F; }
"""


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--silent", action="store_true")
    parser.add_argument("--target", default=None)
    parser.add_argument("--no-desktop", action="store_true")
    args, _ = parser.parse_known_args()

    if args.silent:
        target = args.target
        if not target:
            installed = read_installed()
            target = installed.path if installed else default_target()
        return silent_install(target, not args.no_desktop)

    app = QApplication(sys.argv)
    app.setApplicationName(f"{APP_NAME} Setup")
    app.setStyleSheet(SETUP_QSS)
    window = SetupWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
