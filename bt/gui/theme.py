"""Receiver: тёплая эмаль, механические клавиши и монохромный дисплей."""

from __future__ import annotations

import os
import sys


def _asset(name: str) -> str:
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, "assets", name).replace("\\", "/")


LIGHT = dict(
    BG="#EEEAE2", CARD="#F5F2EB", CARD_HOVER="#FFFCF5", SUBTLE="#E4DFD4",
    TEXT="#262520", MUTED="#5B574D", BORDER="#B9B2A5", BORDER_STRONG="#837B6B",
    PRIMARY="#C44221", PRIMARY_HOVER="#AC361C", PRIMARY_SOFT="#E7D7BC",
    SUCCESS="#36613D", DANGER="#AA3022", WARN="#875818", RING_BG="#AEAF94",
    SCROLL="#ABA492", TOOLTIP_BG="#33312B", HIGHLIGHT="#FFFDF6",
    LCD="#CDD0AE", LCD_TOP="#BEC29F", LCD_TEXT="#292C1E", LCD_MUTED="#494D38",
    LCD_BORDER="#96987F", LCD_SELECTION="#B3B898", SLOT="#26251F",
    KEY_EDGE="#78331F", KEY_LIGHT="#E4825D", FOCUS="#7F3E1B",
)
DARK = dict(
    BG="#302F2B", CARD="#393833", CARD_HOVER="#49473F", SUBTLE="#2B2A26",
    TEXT="#F2EFE6", MUTED="#C2BDB1", BORDER="#56534A", BORDER_STRONG="#757063",
    PRIMARY="#BE4222", PRIMARY_HOVER="#A7371E", PRIMARY_SOFT="#645541",
    SUCCESS="#AACE9E", DANGER="#FFA391", WARN="#E6C288", RING_BG="#687052",
    SCROLL="#777162", TOOLTIP_BG="#191916", HIGHLIGHT="#625E52",
    LCD="#414938", LCD_TOP="#3A4132", LCD_TEXT="#E6EBCF", LCD_MUTED="#C4CCAE",
    LCD_BORDER="#24291F", LCD_SELECTION="#59634B", SLOT="#131411",
    KEY_EDGE="#692F20", KEY_LIGHT="#E78A67", FOCUS="#F1B482",
)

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


def qss() -> str:
    # The short transition at the top of each well simulates a shallow recess;
    # backgrounds remain flat behind text. No external textures or GPU effects.
    def well(shadow: str, face: str) -> str:
        return ("qlineargradient(x1:0,y1:0,x2:0,y2:1, "
                f"stop:0 {shadow}, stop:0.045 {face}, stop:1 {face})")

    return f'''
* {{ font-family: "Segoe UI", sans-serif; font-size: 15px; color: {TEXT}; }}
QMainWindow, QDialog, QWidget#Page {{ background: {BG}; }}
QLabel#Brand, QLabel#Title {{ font-size: 25px; font-weight: 600; }}
QLabel#Filename {{ font-size: 21px; font-weight: 600; }}
QLabel#H1 {{ font-size: 30px; font-weight: 600; }}
QLabel#Subtitle, QLabel#Muted, QLabel#Version, QLabel#Stat {{ color: {MUTED}; }}
QLabel#Stat {{ font-size: 14px; }} QLabel#Version {{ font-size: 12px; padding: 2px 10px; }}
QFrame#Panel, QFrame#Card, QFrame#DropZone {{ background: {well(BORDER, CARD)};
    border: 1px solid {BORDER}; border-top: 2px solid {BORDER_STRONG};
    border-bottom: 2px solid {HIGHLIGHT}; border-radius: 12px; }}
QFrame#DropZone[dragging="true"] {{ background: {PRIMARY_SOFT}; border: 2px solid {FOCUS}; }}
QFrame#FeedSlot, QFrame#Slot {{ background: {SLOT}; border: 2px solid {BORDER_STRONG};
    border-bottom-color: {HIGHLIGHT}; border-radius: 5px; }}
QFrame#LCD {{ background: {well(LCD_TOP, LCD)}; border: 1px solid {LCD_BORDER};
    border-top: 2px solid {LCD_BORDER}; border-bottom: 2px solid {HIGHLIGHT}; border-radius: 10px; }}
QFrame#LCD QLabel, QFrame#LCD QToolButton, QFrame#LCD QListWidget {{ color: {LCD_TEXT}; }}
QFrame#LCD QLabel#Stat, QFrame#LCD QLabel#Muted, QFrame#LCD QLabel#Subtitle {{ color: {LCD_MUTED}; }}
QPushButton {{ background: {CARD}; border: 1px solid {BORDER_STRONG}; border-top-color: {HIGHLIGHT};
    border-bottom-width: 3px; border-radius: 6px; padding: 7px 14px; }}
QPushButton:hover {{ background: {CARD_HOVER}; }}
QPushButton:pressed, QPushButton#Segment:checked {{ background: {PRIMARY_SOFT};
    border-top: 2px solid {BORDER_STRONG}; border-bottom: 1px solid {HIGHLIGHT}; }}
QPushButton#Primary, QDialogButtonBox QPushButton:default {{ color: #FFFFFF; background: {PRIMARY};
    border: 1px solid {KEY_EDGE}; border-top: 2px solid {KEY_LIGHT}; border-bottom-width: 3px;
    border-radius: 7px; padding: 9px 22px; font-weight: 600; }}
QPushButton#Primary:hover, QDialogButtonBox QPushButton:default:hover {{ background: {PRIMARY_HOVER}; }}
QPushButton#Primary:pressed, QDialogButtonBox QPushButton:default:pressed {{ background: {PRIMARY_HOVER}; border-top-color: {KEY_EDGE}; border-bottom-width: 1px; }}
QPushButton#Quiet, QPushButton#Link, QToolButton#RecentsHeader {{ background: transparent;
    border: 1px solid transparent; padding: 5px 8px; color: {TEXT}; }}
QPushButton#Quiet:hover, QPushButton#Link:hover {{ background: {SUBTLE}; }}
QFrame#LCD QToolButton#RecentsHeader {{ color: {LCD_TEXT}; font-weight: 600; }}
QPushButton#Segment {{ text-align: left; padding: 7px 12px; }}
QPushButton#Segment:checked {{ font-weight: 600; }}
QPushButton:focus, QPushButton#Primary:focus, QPushButton#Segment:focus, QPushButton#Quiet:focus,
QPushButton#Link:focus, QDialogButtonBox QPushButton:default:focus, QToolButton:focus {{ border: 2px solid {FOCUS}; }}
QPushButton#Primary:focus, QDialogButtonBox QPushButton:default:focus {{ border-color: {TEXT}; }}
QPushButton:disabled, QPushButton#Primary:disabled {{ background: {SUBTLE}; color: {MUTED}; border-color: {BORDER}; }}
QLineEdit, QComboBox {{ background: {CARD}; border: 1px solid {BORDER}; border-top-color: {BORDER_STRONG};
    border-bottom-color: {HIGHLIGHT}; border-radius: 5px; padding: 6px 10px; selection-background-color: {PRIMARY_SOFT}; selection-color: {TEXT}; }}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {FOCUS}; }}
QComboBox {{ padding-right: 30px; }} QComboBox::drop-down {{ width: 26px; border: none; }}
QComboBox::down-arrow {{ image: url("{_asset('chevron_dark.png' if _dark else 'chevron_light.png')}"); width: 12px; height: 12px; }}
QComboBox QAbstractItemView, QMenu {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER_STRONG};
    selection-background-color: {PRIMARY_SOFT}; selection-color: {TEXT}; }}
QProgressBar {{ background: {LCD}; border: 1px solid {LCD_BORDER}; border-radius: 4px; padding: 2px; color: {LCD_TEXT}; text-align: center; }}
QProgressBar::chunk {{ width: 14px; margin-right: 2px; background: {LCD_TEXT}; border-radius: 2px; }}
QListWidget {{ background: transparent; border: none; }}
QListWidget::item {{ padding: 7px 6px; border-bottom: 1px solid {BORDER}; }}
QListWidget::item:selected {{ background: {PRIMARY_SOFT}; color: {TEXT}; }}
QFrame#LCD QListWidget::item {{ color: {LCD_TEXT}; border-color: {LCD_BORDER}; }}
QFrame#LCD QListWidget::item:selected {{ background: {LCD_SELECTION}; color: {LCD_TEXT}; }}
QTableWidget {{ background: {CARD}; gridline-color: {BORDER}; selection-background-color: {PRIMARY_SOFT}; selection-color: {TEXT}; }}
QHeaderView::section {{ background: {SUBTLE}; padding: 6px; border: none; }}
QScrollBar:vertical {{ background: {BG}; width: 10px; }} QScrollBar::handle:vertical {{ background: {SCROLL}; min-height: 28px; border-radius: 4px; }}
QToolTip {{ background: {TOOLTIP_BG}; color: white; border: 1px solid {BORDER_STRONG}; padding: 5px; }}
QStatusBar, QStatusBar::item {{ border: none; background: {BG}; }}
'''
