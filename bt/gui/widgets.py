"""Мелкие виджеты: зона перетаскивания, кольцо прогресса, обложка."""

from __future__ import annotations

import os

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QToolButton,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import theme

ALLOWED = (".epub", ".fb2", ".pdf", ".zip")


class DropZone(QFrame):
    """Приёмный лоток: файл можно перетащить или выбрать с клавиатуры."""

    fileChosen = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(300)
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("dragging", False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(8)
        layout.addStretch()

        title = QLabel("Перетащи сюда книгу")
        title.setObjectName("H1")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        hint = QLabel("EPUB · FB2 · PDF с текстом")
        hint.setObjectName("Subtitle")
        hint.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint)

        layout.addSpacing(12)
        slot = QFrame()
        slot.setObjectName("FeedSlot")
        slot.setFixedHeight(14)
        slot.setFixedWidth(460)
        slot.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout.addWidget(slot, alignment=Qt.AlignHCenter)
        layout.addSpacing(16)
        button = QPushButton("Выбрать файл")
        button.setObjectName("Primary")
        button.setMinimumWidth(210)
        button.clicked.connect(self._browse)
        layout.addWidget(button, alignment=Qt.AlignHCenter)
        layout.addStretch()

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
        if any(u.isLocalFile() and u.toLocalFile().lower().endswith(ALLOWED) for u in event.mimeData().urls()):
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
    """Сегментная шкала с процентом; сохраняет интерфейс старого индикатора."""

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


class CoverView(QLabel):
    """Обложка книги или аккуратная заглушка с названием."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(150, 220)
        self.setAlignment(Qt.AlignCenter)
        self.setObjectName("BookCover")

    def set_book(self, title: str, data: bytes | None) -> None:
        pixmap = QPixmap()
        # Совсем маленькие «картинки» — это заглушки из демо-файлов, а не обложки.
        if data and len(data) > 1024 and pixmap.loadFromData(data):
            self.setPixmap(pixmap.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
            return

        placeholder = QPixmap(self.size())
        placeholder.fill(Qt.transparent)
        painter = QPainter(placeholder)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(placeholder.rect(), QColor("#48493c"))
        painter.fillRect(7, 0, 2, self.height(), QColor("#949580"))
        painter.setPen(QColor("#f5f2dd"))
        font = QFont(self.font())
        font.setPointSize(11)
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        painter.drawText(
            QRectF(12, 20, self.width() - 24, self.height() - 40),
            Qt.AlignCenter | Qt.TextWordWrap,
            title[:120],
        )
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


class RecentsPanel(QFrame):
    """Свёрнутый список недавних книг с плавным раскрытием."""

    fileChosen = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("LCD")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 12, 18, 12)
        layout.setSpacing(2)

        self.header = QToolButton()
        self.header.setObjectName("RecentsHeader")
        self.header.setCheckable(True)
        self.header.setArrowType(Qt.RightArrow)
        self.header.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.header.setText("Недавние книги")
        self.header.setCursor(Qt.PointingHandCursor)
        self.header.clicked.connect(self._toggle)
        layout.addWidget(self.header, alignment=Qt.AlignLeft)

        self.body = QWidget()
        body_layout = QVBoxLayout(self.body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        self.list = QListWidget()
        self.list.itemClicked.connect(self._open_item)
        self.list.itemActivated.connect(lambda item: self._open_item(item) if self.isVisible() else None)
        body_layout.addWidget(self.list)
        self.body.setMaximumHeight(0)
        layout.addWidget(self.body)

        self._anim = QPropertyAnimation(self.body, b"maximumHeight", self)
        self._anim.setDuration(220)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._initialized = False

    # ------------------------------------------------------------------ данные

    def set_recents(self, paths: list[str]) -> None:
        self.list.clear()
        for path in paths[:6]:
            if not os.path.exists(path):
                continue
            item = QListWidgetItem(f"{os.path.basename(path)}   ·   {human_size(path)}")
            item.setData(Qt.UserRole, path)
            self.list.addItem(item)

        has_items = self.list.count() > 0
        self.header.setEnabled(has_items)
        self.header.setText(f"Недавние книги · {self.list.count()}" if has_items else "Недавние книги")
        if has_items and not self._initialized:
            self.header.setChecked(True)
            self.header.setArrowType(Qt.DownArrow)
            self._initialized = True
        if not has_items:
            self._collapse(immediate=True)
            self._initialized = False
        elif self.header.isChecked():
            self.body.setMaximumHeight(self._target_height())

    def _open_item(self, item: QListWidgetItem) -> None:
        path = item.data(Qt.UserRole)
        if path:
            self.fileChosen.emit(path)

    # --------------------------------------------------------------- анимация

    def _toggle(self, checked: bool) -> None:
        if checked:
            self._expand()
        else:
            self._collapse()

    def _target_height(self) -> int:
        count = self.list.count()
        if not count:
            return 0
        row = self.list.sizeHintForRow(0) + 8
        return min(row * count + 8, 190)

    def _expand(self) -> None:
        self.header.setArrowType(Qt.DownArrow)
        self._animate(self._target_height())

    def _collapse(self, immediate: bool = False) -> None:
        self.header.setArrowType(Qt.RightArrow)
        self.header.setChecked(False)
        if immediate:
            self.body.setMaximumHeight(0)
            return
        self._animate(0)

    def _animate(self, target: int) -> None:
        self._anim.stop()
        self._anim.setStartValue(self.body.maximumHeight())
        self._anim.setEndValue(target)
        self._anim.start()
