"""Мелкие виджеты «Приёмника»: лоток, шкала, обложка и плашка недавних книг."""

from __future__ import annotations

import os

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QStyledItemDelegate,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import theme

ALLOWED = (".epub", ".fb2", ".pdf", ".zip")

#: Доли высоты лотка из референса: заголовок, слот, клавиша.
TITLE_AT = 0.21
SLOT_AT = 0.47
KEY_AT = 0.74
SLOT_WIDTH = 0.91


class DropZone(QFrame):
    """Приёмный лоток: сюда кидают книгу или жмут клавишу под слотом."""

    fileChosen = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(300)
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("dragging", False)

        layout = QVBoxLayout(self)
        # Материал рисуется рамкой QSS, поэтому запас внутри небольшой.
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(0)

        self._title = QLabel("Перетащи сюда книгу")
        self._title.setObjectName("Display")
        self._title.setAlignment(Qt.AlignCenter)

        self._hint = QLabel("EPUB · FB2 · PDF с текстом")
        self._hint.setObjectName("Subtitle")
        self._hint.setAlignment(Qt.AlignCenter)

        self._slot = QFrame()
        self._slot.setObjectName("FeedSlot")
        self._slot.setFixedHeight(43)
        self._slot.setAttribute(Qt.WA_TransparentForMouseEvents)

        self._button = QPushButton("Выбрать файл")
        self._button.setObjectName("Primary")
        self._button.setCursor(Qt.PointingHandCursor)
        self._button.setMinimumWidth(210)
        self._button.clicked.connect(self._browse)

        layout.addStretch(21)
        layout.addWidget(self._title)
        layout.addSpacing(6)
        layout.addWidget(self._hint)
        layout.addStretch(26)
        layout.addWidget(self._slot, alignment=Qt.AlignHCenter)
        layout.addStretch(27)
        layout.addWidget(self._button, alignment=Qt.AlignHCenter)
        layout.addStretch(26)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._slot.setFixedWidth(max(160, int(self.width() * SLOT_WIDTH) - 36))

    def refresh_theme(self) -> None:
        self.update()

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Выбери книгу", "", "Книги (*.epub *.fb2 *.pdf *.zip)"
        )
        if path:
            self.fileChosen.emit(path)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self._browse()
        super().mousePressEvent(event)

    def dragEnterEvent(self, event) -> None:  # noqa: N802
        if any(u.isLocalFile() and u.toLocalFile().lower().endswith(ALLOWED)
               for u in event.mimeData().urls()):
            event.acceptProposedAction()
            self._set_dragging(True)

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        self._set_dragging(False)

    def dropEvent(self, event) -> None:  # noqa: N802
        self._set_dragging(False)
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith(ALLOWED):
                self.fileChosen.emit(path)
                event.acceptProposedAction()
                return

    def _set_dragging(self, value: bool) -> None:
        self.setProperty("dragging", value)
        self.style().unpolish(self)
        self.style().polish(self)


class ProgressRing(QWidget):
    """Сегментная шкала на оливковом дисплее: 40 делений и процент справа."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._value = 0
        self.setMinimumSize(200, 46)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAccessibleName("Ход перевода")

    def set_value(self, value: int) -> None:
        self._value = max(0, min(100, int(value)))
        self.setAccessibleDescription(f"{self._value}%")
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        ink = QColor(theme.LCD_TEXT)
        percent_width = 74
        width = max(120, self.width() - percent_width - 12)
        bar = QRectF(2, 8, width, 30)
        painter.setPen(QPen(ink, 2))
        painter.drawRoundedRect(bar, 5, 5)
        painter.setPen(Qt.NoPen)
        painter.setBrush(ink)
        step = (width - 8) / 40
        for i in range(round(40 * self._value / 100)):
            painter.drawRoundedRect(QRectF(6 + i * step, 12, max(1, step - 2), 22), 2, 2)
        font = QFont(self.font())
        font.setPointSize(16)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(ink)
        painter.drawText(QRectF(width + 12, 0, percent_width - 4, 46),
                         Qt.AlignRight | Qt.AlignVCenter, f"{self._value}%")


def _document_icon(size: int = 34) -> QPixmap:
    """Значок файла в духе макета: тонкий контур с загнутым уголком."""
    ratio = 2
    pixmap = QPixmap(size * ratio, size * ratio)
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(theme.LCD_TEXT), 1.6))
    w, h, fold = size - 12, size - 4, 8
    x, y = 5, 2
    path = QPainterPath()
    path.moveTo(x, y)
    path.lineTo(x + w - fold, y)
    path.lineTo(x + w, y + fold)
    path.lineTo(x + w, y + h)
    path.lineTo(x, y + h)
    path.closeSubpath()
    painter.drawPath(path)
    painter.drawLine(x + w - fold, y, x + w - fold, y + fold)
    painter.drawLine(x + w - fold, y + fold, x + w, y + fold)
    painter.end()
    return pixmap


class _RecentDelegate(QStyledItemDelegate):
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.text = ''  # The row widget paints the label; keep the accessible model text.


class RecentsPanel(QFrame):
    """Плашка недавних книг: заголовок и строки, список виден сразу."""

    fileChosen = Signal(str)

    ROW = 64

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("LCD")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 20, 26, 20)
        layout.setSpacing(10)

        # Остаётся QToolButton ради совместимости со снимками экранов,
        # но выглядит и ведёт себя как обычный заголовок.
        self.header = QToolButton()
        self.header.setObjectName("RecentsHeader")
        self.header.setCheckable(False)
        self.header.setArrowType(Qt.NoArrow)
        self.header.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.header.setText("Недавние книги")
        self.header.setCursor(Qt.ArrowCursor)
        self.header.setEnabled(False)
        layout.addWidget(self.header, alignment=Qt.AlignLeft)

        self.list = QListWidget()
        self.list.setItemDelegate(_RecentDelegate(self.list))
        self.list.setFrameShape(QFrame.NoFrame)
        self.list.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setSelectionMode(QListWidget.NoSelection)
        self.list.itemClicked.connect(self._open_item)
        self.list.itemActivated.connect(self._open_item)
        layout.addWidget(self.list, stretch=1)

    # ------------------------------------------------------------------ данные

    def set_recents(self, paths: list[str]) -> None:
        self.list.clear()
        for path in paths[:3]:
            if not os.path.exists(path):
                continue
            name = os.path.basename(path)
            item = QListWidgetItem(f"{name}   ·   {human_size(path)}")
            item.setData(Qt.UserRole, path)
            item.setSizeHint(QSize(0, self.ROW))
            self.list.addItem(item)
            self.list.setItemWidget(item, self._row(path))
        self.body = self.list
        self.list.setMinimumHeight(self.ROW * self.list.count() if self.list.count() else 0)

    def _row(self, path: str) -> QWidget:
        wrap = QWidget()
        wrap.setAttribute(Qt.WA_TransparentForMouseEvents)
        wrap.setStyleSheet('background: transparent;')
        col = QVBoxLayout(wrap)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)

        row = QWidget()
        row.setAttribute(Qt.WA_TransparentForMouseEvents)
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(14)

        icon = QLabel()
        icon.setPixmap(_document_icon(34))
        icon.setFixedSize(34, 34)
        line.addWidget(icon, alignment=Qt.AlignVCenter)

        name = QLabel(os.path.basename(path))
        name.setObjectName("RecentText")
        line.addWidget(name, alignment=Qt.AlignVCenter)
        line.addStretch(1)

        size = QLabel(human_size(path))
        size.setObjectName("Stat")
        size.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        line.addWidget(size, alignment=Qt.AlignVCenter)

        mark = QFrame()
        mark.setFixedHeight(1)
        mark.setStyleSheet(f"background: {theme.LCD_SELECTION}; border: none;")

        col.addWidget(row)
        col.addWidget(mark)
        return wrap

    def _open_item(self, item: QListWidgetItem) -> None:
        path = item.data(Qt.UserRole)
        if path:
            self.fileChosen.emit(path)


class CoverView(QLabel):
    """Обложка книги или аккуратная заглушка с названием."""

    WIDTH = 176
    HEIGHT = 226

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.setAlignment(Qt.AlignCenter)
        self.setObjectName("BookCover")
        self._title = ""

    def set_book(self, title: str, data: bytes | None) -> None:
        self._title = title
        pixmap = QPixmap()
        # Совсем маленькие «картинки» — заглушки из демо-файлов, а не обложки.
        if data and len(data) > 1024 and pixmap.loadFromData(data):
            self.setPixmap(pixmap.scaled(self.size(), Qt.KeepAspectRatio,
                                         Qt.SmoothTransformation))
            return

        placeholder = QPixmap(self.size())
        placeholder.fill(Qt.transparent)
        painter = QPainter(placeholder)
        painter.setRenderHint(QPainter.Antialiasing)
        body_color = "#3E3D36" if theme.is_dark() else "#48493C"
        spine_color = "#6E6B5E" if theme.is_dark() else "#949580"
        painter.fillRect(placeholder.rect(), QColor(body_color))
        painter.fillRect(9, 0, 3, self.height(), QColor(spine_color))
        painter.setPen(QColor("#F5F2DD"))
        font = QFont(self.font())
        font.setPointSize(12)
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        painter.drawText(QRectF(16, 24, self.width() - 32, self.height() - 48),
                         Qt.AlignCenter | Qt.TextWordWrap, title[:160])
        painter.end()
        self.setPixmap(placeholder)


def human_size(path: str) -> str:
    try:
        size = os.path.getsize(path)
    except OSError:
        return ""
    if size > 1024 * 1024:
        return f"{size / (1024 * 1024):.1f} МБ"
    return f"{max(1, size // 1024)} КБ"
