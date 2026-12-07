"""«Приёмник»: тёплая эмаль, механические клавиши и оливковый дисплей.

Материалы — не градиенты «на глаз», а срезы из утверждённого макета: файлы в
``assets/receiver`` собирает ``make_materials.py`` из настоящих строк пикселей
референса. В интерфейс они попадают через ``border-image`` (9-slice), поэтому
тянутся на любой размер окна без мыла и без запечённого текста.
"""

from __future__ import annotations

import os
import sys

try:  # текстуры клавиш собирает отдельный модуль ведущего
    from .keycaps import keycap_qss
except ImportError:  # модуль ещё не подключён — клавиша рисуется градиентом ниже
    def keycap_qss(_asset, _dark) -> str:  # type: ignore[misc]
        return ""


def _asset(name: str) -> str:
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, "assets", name).replace("\\", "/")


def material(name: str) -> str:
    """Путь к материалу: ``plate``, ``lcd``, ``slot``, ``field`` с учётом темы."""
    suffix = "_dark" if _dark else ""
    return _asset(f"receiver/{name}{suffix}.png")


LIGHT = dict(
    BG="#EFEBE4", CARD="#E8E4DE", CARD_HOVER="#F3EFE9", SUBTLE="#E2DDD4",
    TEXT="#262520", MUTED="#5B574D", BORDER="#B9B2A5", BORDER_STRONG="#8B8374",
    PRIMARY="#C44221", PRIMARY_HOVER="#AC361C", PRIMARY_SOFT="#E7D7BC",
    SUCCESS="#36613D", DANGER="#AA3022", WARN="#875818", RING_BG="#AEAF94",
    SCROLL="#ABA492", TOOLTIP_BG="#33312B", HIGHLIGHT="#FFFDF6",
    LCD="#C3C7A7", LCD_TOP="#BEC29F", LCD_TEXT="#2C2F1F", LCD_MUTED="#4E5339",
    LCD_BORDER="#96987F", LCD_SELECTION="#B7BC9C", SLOT="#26251F",
    KEY_EDGE="#78331F", KEY_LIGHT="#E4825D", FOCUS="#7F3E1B",
)
DARK = dict(
    BG="#2B2A27", CARD="#383732", CARD_HOVER="#454440", SUBTLE="#262521",
    TEXT="#F2EFE6", MUTED="#C2BDB1", BORDER="#56534A", BORDER_STRONG="#757063",
    PRIMARY="#BE4222", PRIMARY_HOVER="#A7371E", PRIMARY_SOFT="#645541",
    SUCCESS="#AACE9E", DANGER="#FFA391", WARN="#E6C288", RING_BG="#687052",
    SCROLL="#777162", TOOLTIP_BG="#191916", HIGHLIGHT="#625E52",
    LCD="#414938", LCD_TOP="#3A4132", LCD_TEXT="#E6EBCF", LCD_MUTED="#C4CCAE",
    LCD_BORDER="#24291F", LCD_SELECTION="#59634B", SLOT="#131411",
    KEY_EDGE="#692F20", KEY_LIGHT="#E78A67", FOCUS="#F1B482",
)

#: Срезы заданы в пикселях исходного PNG (он 2×), рамка — в CSS-пикселях.
SLICE = {
    "plate": ("66 40 50 40", "8px"),
    "lcd": ("56 40 26 40", "18px"),
    "receipt": ("56 40 26 40", "10px"),
    "slot": ("22 26 26 26", "6px"),
    "field": ("18 28 16 28", "8px"),
}

_dark = False
_current = LIGHT
globals().update(LIGHT)


def set_mode(dark: bool) -> None:
    global _dark, _current
    _dark = bool(dark)
    _current = DARK if _dark else LIGHT
    globals().update(_current)


def is_dark() -> bool:
    return _dark


def system_is_dark() -> bool:
    if os.name != "nt":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return value == 0
    except OSError:
        return False


def _frame(name: str, material_name: str | None = None) -> str:
    slice_, border = SLICE[name]
    return (f"border: {border} solid transparent;"
            f" border-image: url(\"{material(material_name or name)}\") {slice_} stretch stretch;")


def qss() -> str:
    from .faceplate import faceplate_qss
    return _base_qss() + keycap_qss(_asset, _dark) + faceplate_qss(_asset, _dark)


def _base_qss() -> str:
    # Клавиша: настоящий профиль из макета — тёмный тёплый кант, блик,
    # красное лицо и затемнение к нижней кромке.
    key = (
        f"qlineargradient(x1:0,y1:0,x2:0,y2:1,"
        f" stop:0 #B0705F, stop:0.05 #B0705F, stop:0.07 #F0704F,"
        f" stop:0.10 #FB8A64, stop:0.20 {PRIMARY}, stop:0.74 {PRIMARY},"
        f" stop:0.88 #C0401F, stop:1 #A32C13)"
    )
    key_hover = (
        f"qlineargradient(x1:0,y1:0,x2:0,y2:1,"
        f" stop:0 #B0705F, stop:0.05 #B0705F, stop:0.07 #F0704F,"
        f" stop:0.10 #FB8A64, stop:0.20 {PRIMARY_HOVER}, stop:0.74 {PRIMARY_HOVER},"
        f" stop:0.88 #AF381A, stop:1 #93270F)"
    )
    return f'''
* {{ font-family: "Segoe UI", sans-serif; font-size: 15px; color: {TEXT}; }}
QMainWindow, QDialog, QWidget#Page {{ background: {BG}; }}
QFrame#Header {{ background: {BG}; border: none; border-bottom: 1px solid {BORDER}; }}
QFrame#HeaderRule {{ background: {BORDER}; border: none; }}
QFrame#Receipt {{ {_frame("plate")} }}
QLabel#Brand {{ font-size: 26px; font-weight: 600; letter-spacing: 0.2px; }}
QLabel#Title {{ font-size: 22px; font-weight: 600; }}
QLabel#Filename {{ font-size: 21px; font-weight: 600; }}
QLabel#H1 {{ font-size: 30px; font-weight: 600; }}
QLabel#Display {{ font-size: 40px; font-weight: 600; color: {LCD_TEXT}; }}
QLabel#Subtitle, QLabel#Muted, QLabel#Version, QLabel#Stat {{ color: {MUTED}; }}
QLabel#FieldLabel {{ color: {MUTED}; font-size: 14px; }}
QLabel#Stat {{ font-size: 14px; }} QLabel#Version {{ font-size: 12px; padding: 2px 10px; }}
QFrame#Panel, QFrame#Card, QFrame#DropZone {{ {_frame("plate")} }}
QFrame#DropZone[dragging="true"] {{ border-image: none; background: {PRIMARY_SOFT};
    border: 2px solid {FOCUS}; border-radius: 12px; }}
QFrame#FeedSlot {{ background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
    stop:0 #0B0B09, stop:0.30 #1C1B18, stop:0.72 #2A2823, stop:1 #35322C);
    border: none; border-bottom: 1px solid #4F4A40; border-radius: 5px; }}
QFrame#LCD {{ {_frame("lcd")} }}
QFrame#Receipt {{ {_frame("receipt", "lcd")} }}
QFrame#Receipt QLabel, QFrame#Receipt QLabel#Stat, QFrame#Receipt QLabel#Muted {{ color: {LCD_TEXT}; }}
QFrame#LCD QLabel, QFrame#LCD QToolButton, QFrame#LCD QListWidget {{ color: {LCD_TEXT}; }}
QFrame#LCD QLabel#Stat, QFrame#LCD QLabel#Muted, QFrame#LCD QLabel#Subtitle,
QFrame#LCD QLabel#FieldLabel {{ color: {LCD_MUTED}; }}
QFrame#LCD QLabel#Display {{ color: {LCD_TEXT}; }}
QPushButton {{ background: {CARD_HOVER}; border: 1px solid {BORDER_STRONG};
    border-top-color: {HIGHLIGHT}; border-bottom-width: 3px; border-radius: 6px;
    padding: 7px 14px; }}
QPushButton:hover {{ background: {HIGHLIGHT}; }}
QPushButton:pressed, QPushButton#Segment:checked {{ background: {PRIMARY_SOFT};
    border-top: 2px solid {BORDER_STRONG}; border-bottom: 1px solid {HIGHLIGHT}; }}
QPushButton#Primary, QDialogButtonBox QPushButton:default {{ color: #FFFFFF;
    background: {key}; border: 1px solid {KEY_EDGE}; border-top: 2px solid {KEY_LIGHT};
    border-bottom-width: 3px; border-radius: 9px; padding: 10px 24px; font-weight: 600;
    min-width: 140px; min-height: 38px; }}
QFrame#DropZone QPushButton#Primary {{ padding: 11px 28px; min-width: 296px; min-height: 44px; }}
QPushButton#Primary:hover, QDialogButtonBox QPushButton:default:hover {{ background: {key_hover}; }}
QPushButton#Primary:pressed, QDialogButtonBox QPushButton:default:pressed {{
    background: {KEY_EDGE}; border-top-color: {KEY_EDGE}; border-bottom-width: 1px; padding-top: 11px; }}
QPushButton#Quiet, QPushButton#Link, QToolButton#RecentsHeader {{ background: transparent;
    border: 1px solid transparent; padding: 5px 8px; color: {TEXT}; }}
QPushButton#Quiet:hover, QPushButton#Link:hover {{ background: {SUBTLE}; border-radius: 6px; }}
QToolButton#RecentsHeader {{ font-size: 17px; font-weight: 600; padding: 0; }}
QToolButton#RecentsHeader:hover {{ background: transparent; }}
QFrame#LCD QToolButton#RecentsHeader {{ color: {LCD_TEXT}; }}
QPushButton#Segment {{ text-align: left; padding: 7px 12px; }}
QPushButton#Segment:checked {{ font-weight: 600; }}
QPushButton#HeaderAction {{ background: transparent; border: 1px solid transparent;
    padding: 5px 10px; color: {MUTED}; }}
QPushButton#HeaderAction:hover {{ color: {TEXT}; background: {SUBTLE}; border-radius: 6px; }}
QPushButton:focus, QPushButton#Primary:focus, QPushButton#Segment:focus, QPushButton#Quiet:focus,
QPushButton#Link:focus, QPushButton#HeaderAction:focus,
QDialogButtonBox QPushButton:default:focus, QToolButton:focus {{ border: 2px solid {FOCUS}; }}
QPushButton#Primary:focus, QDialogButtonBox QPushButton:default:focus {{ border-color: {TEXT}; }}
QPushButton:disabled, QPushButton#Primary:disabled {{ background: {SUBTLE}; color: {MUTED};
    border-color: {BORDER}; }}
QLineEdit, QComboBox {{ background: {HIGHLIGHT}; border: 1px solid {BORDER};
    border-top-color: {BORDER_STRONG}; border-bottom-color: {BORDER_STRONG};
    border-radius: 6px; padding: 5px 9px; min-height: 20px;
    selection-background-color: {PRIMARY_SOFT}; selection-color: {TEXT}; }}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {FOCUS}; padding: 4px 8px;
    background: {CARD_HOVER}; }}
QComboBox {{ padding-right: 26px; }} QComboBox::drop-down {{ width: 22px; border: none; }}
QComboBox::down-arrow {{ image: url("{_asset('chevron_dark.png' if _dark else 'chevron_light.png')}");
    width: 12px; height: 12px; }}
QComboBox QAbstractItemView, QMenu {{ background: {CARD_HOVER}; color: {TEXT};
    border: 1px solid {BORDER_STRONG}; selection-background-color: {PRIMARY_SOFT};
    selection-color: {TEXT}; }}
QProgressBar {{ background: {LCD}; border: 1px solid {LCD_BORDER}; border-radius: 4px;
    padding: 2px; color: {LCD_TEXT}; text-align: center; }}
QProgressBar::chunk {{ width: 14px; margin-right: 2px; background: {LCD_TEXT}; border-radius: 2px; }}
QListWidget {{ background: transparent; border: none; }}
QListWidget::item {{ padding: 0px; border: none; }}
QListWidget::item:selected {{ background: transparent; }}
QFrame#LCD QListWidget::item {{ color: {LCD_TEXT}; }}
QTableWidget {{ background: {CARD_HOVER}; gridline-color: {BORDER};
    selection-background-color: {PRIMARY_SOFT}; selection-color: {TEXT}; }}
QHeaderView::section {{ background: {SUBTLE}; padding: 6px; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; }}
QScrollBar::handle:vertical {{ background: {SCROLL}; min-height: 28px; border-radius: 4px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {TOOLTIP_BG}; color: white; border: 1px solid {BORDER_STRONG}; padding: 5px; }}
QStatusBar, QStatusBar::item {{ border: none; background: {BG}; }}
'''
