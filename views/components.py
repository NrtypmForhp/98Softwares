# **********************************************
# ---------------- 98 SOFTWARES ----------------
# ----------------- COMPONENTS -----------------
# **********************************************

from PySide6.QtWidgets import (QLabel, QPushButton, QSizePolicy, QLineEdit, QTextEdit, QFrame, QComboBox, QTableWidget, QCalendarWidget, QWidget, QTimeEdit,
                                QDialog, QVBoxLayout, QHBoxLayout, QAbstractItemView, QTableWidgetItem, QHeaderView, QSpinBox, QAbstractSpinBox)
from PySide6.QtCore import Qt, QSize, Signal, QDate, QTime, QTimer
from PySide6.QtGui import QMouseEvent, QColor, QTextCharFormat

# Session import
from modules.session import session

class WrappedLabel(QLabel):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)

        # Enable word wrap
        self.setWordWrap(True)

        # Enable expand to occupy all the space neccessary
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        def hasHeightForWidth(self) -> bool:
            return True

        def heightForWidth(self, width: int) -> int:
            if width <= 0:
                width = self.minimumWidth() or 360
            margins = self.contentsMargins()
            inner_width = max(1, width - margins.left() - margins.right())
            doc_height = self.fontMetrics().boundingRect(
                0,
                0,
                inner_width,
                0,
                Qt.TextFlag.TextWordWrap | self.alignment(),
                self.text(),
            ).height()
            return doc_height + margins.top() + margins.bottom()

class ExpandedLineEdit(QLineEdit):
    def __init__(self, parent=None):
        super().__init__(parent)

        # Enable expand to occupy all the space
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

class ExpandedTextEdit(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)

        # Enable expand to occupy all the space
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

class ExpandedFrame(QFrame):
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        # Enable expand to occupy all the space
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def mousePressEvent(self, event:QMouseEvent):
        # Emit signal for left button
        if event.button() == Qt.MouseButton.LeftButton: # LeftButton
            self.clicked.emit()
        super().mousePressEvent(event)

class ExpandedTableWidget(QTableWidget):
    def __init__(self, rows:int=0, columns:int=0, parent=None):
        super().__init__(rows, columns, parent)

        # Enable expand to occupy all the space
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        # Enable word wrap
        self.setWordWrap(True)
        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

class ReorderableTableWidget(QTableWidget):
    rows_reordered = Signal()

    def __init__(self, rows: int = 0, columns: int = 0, parent=None):
        super().__init__(rows, columns, parent)

        # Enable expand to occupy all the space
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        # Enable word wrap
        self.setWordWrap(True)
        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDragDropOverwriteMode(False)

    def dropEvent(self, event):
        source_row = self.currentRow()
        if source_row < 0:
            event.ignore()
            return

        drop_pos = event.position().toPoint()
        target_index = self.indexAt(drop_pos)
        indicator = self.dropIndicatorPosition()

        if target_index.isValid():
            raw_target = target_index.row()
            if indicator == QAbstractItemView.DropIndicatorPosition.BelowItem:
                target_row = raw_target + 1
            else:
                target_row = raw_target + 1 if raw_target > source_row else raw_target
        else:
            target_row = self.rowCount()

        if target_row > source_row:
            target_row -= 1

        max_row = max(0, self.rowCount() - 1)
        target_row = max(0, min(target_row, max_row))

        if target_row == source_row:
            event.ignore()
            return

        row_data = []
        for col in range(self.columnCount()):
            item = self.item(source_row, col)
            text = item.text() if item is not None else ""
            user_data = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
            row_data.append((text, user_data))

        self.removeRow(source_row)
        self.insertRow(target_row)

        for col, (text, user_data) in enumerate(row_data):
            new_item = QTableWidgetItem(text)
            if user_data is not None:
                new_item.setData(Qt.ItemDataRole.UserRole, user_data)
            self.setItem(target_row, col, new_item)

        self.selectRow(target_row)
        self.setCurrentCell(target_row, 0)
        event.acceptProposedAction()
        self.rows_reordered.emit()

class NonScrollingComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)

    def wheelEvent(self, event):
        event.ignore()

class InputDialog(QDialog):
    def __init__(self, title:str, message:str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)

        layout = QVBoxLayout(self)

        # Message
        l_message = WrappedLabel(text=message)
        layout.addWidget(l_message)

        # Text field
        self.le_input = QLineEdit()
        layout.addWidget(self.le_input)

        # Confirm and Cancel buttons
        b_layout = QHBoxLayout()

        b_confirm = QPushButton(session.get("msg")["main_messages"]["confirm"])
        b_confirm.setAccessibleName("b_main")
        b_confirm.clicked.connect(self.accept)
        b_layout.addWidget(b_confirm)

        b_cancel = QPushButton(session.get("msg")["main_messages"]["cancel"])
        b_cancel.setAccessibleName("b_red")
        b_cancel.clicked.connect(self.reject)
        b_layout.addWidget(b_cancel)

        layout.addLayout(b_layout)

    def get_text(self) -> str:
        return self.le_input.text()

class ConfirmDialog(QDialog):
    def __init__(self, title:str, message:str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)

        layout = QVBoxLayout(self)

        # Message
        l_message = WrappedLabel(text=message)
        layout.addWidget(l_message)

        # Confirm and Cancel buttons
        b_layout = QHBoxLayout()

        b_confirm = QPushButton(session.get("msg")["main_messages"]["confirm"])
        b_confirm.setAccessibleName("b_main")
        b_confirm.clicked.connect(self.accept)
        b_layout.addWidget(b_confirm)

        b_cancel = QPushButton(session.get("msg")["main_messages"]["cancel"])
        b_cancel.setAccessibleName("b_red")
        b_cancel.clicked.connect(self.reject)
        b_layout.addWidget(b_cancel)

        layout.addLayout(b_layout)

class ProportionalImageLabel(QLabel):
    def __init__(self, pixmap, parent=None):
        super().__init__(parent)
        self.original_pixmap = pixmap
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

    def sizeHint(self):
        if self.original_pixmap.isNull():
            return super().sizeHint()

        # Calculate the proportional width based on the current height of the widget
        current_height = self.height() if self.height() > 0 else 130
        aspect_ratio = self.original_pixmap.width() / self.original_pixmap.height()
        calculated_width = int(current_height * aspect_ratio)

        return QSize(calculated_width, current_height)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self.original_pixmap.isNull():
            # Resize pixmap to adapt original height
            scaled = self.original_pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.setPixmap(scaled)

class RangeCalendarWidget(QCalendarWidget):
    dateRangeChanged = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)

        today = QDate.currentDate()
        self._start_date: QDate | None = today
        self._end_date: QDate | None = None

        # Set styles
        colors = self._get_style_colors()

        self._endpoint_format =QTextCharFormat()
        self._endpoint_format.setBackground(colors[0])
        self._endpoint_format.setForeground(colors[1])

        self._range_format = QTextCharFormat()
        self._range_format.setBackground(colors[1])
        self._range_format.setForeground(colors[0])

        self.setSelectedDate(today)
        self.clicked.connect(self._on_date_clicked)

    def _clear_formats(self) -> None:
        self.setDateTextFormat(QDate(), QTextCharFormat())

    def _apply_range_formats(self) -> None:
        self._clear_formats()
        if not self._start_date: return

        if not self._end_date or self._start_date == self._end_date:
            self.setDateTextFormat(self._start_date, self._endpoint_format)
            return

        start, end = self._start_date, self._end_date
        if start > end:
            start, end = end, start

        current = start.addDays(1)
        while current < end:
            self.setDateTextFormat(current, self._range_format)
            current = current.addDays(1)

        self.setDateTextFormat(start, self._range_format)
        self.setDateTextFormat(end, self._range_format)

    def _on_date_clicked(self, date: QDate) -> None:
        if self._start_date is None or (self._start_date is not None and self._end_date is not None):
            self._start_date = date
            self._end_date = None
            self._apply_range_formats()
            self._emit_range_signal()
            return

        if date < self._start_date:
            self._end_date = self._start_date
            self._start_date = date
        else:
            self._end_date = date

        self._apply_range_formats()
        self._emit_range_signal()

    def get_date_range(self) -> dict | None:
        if not self._start_date:
            return None
        start = self._start_date
        end = self._end_date or self._start_date
        if start > end:
            start, end = end, start
        return {
            "start_day": start.toString("dd/MM/yyyy"),
            "end_day": end.toString("dd/MM/yyyy"),
            "numeric_start_day": int(start.toString("yyyyMMdd")),
            "numeric_end_day": int(end.toString("yyyyMMdd")),
            "is_single_day": start == end
        }

    def reset_to_today(self) -> None:
        today = QDate.currentDate()
        self._start_date = today
        self._end_date = today
        self.setSelectedDate(today)
        self._apply_range_formats()
        self._emit_range_signal()

    def _emit_range_signal(self) -> None:
        self.dateRangeChanged.emit(self.get_date_range())

    def _get_style_colors(self) -> tuple[QColor, QColor]:
        # 1) Background non selected color - Selected color
        # 2) Non selected color - Background selected color

        settings = session.get("settings") or {}
        style_mode = str(settings.get("style", "dark")).strip().lower()

        # Dark style
        if style_mode == "dark":
            return QColor(36, 36, 36), QColor(253, 222, 85)

        # Light style
        elif style_mode == "light":
            return QColor(250, 250, 245), QColor(10, 10, 10)

        # Default dark style
        else:
            return QColor(36, 36, 36), QColor(253, 222, 85)

class TimeRangeWidget(QWidget):
    timeRangeChanged = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)

        self.start_edit = QTimeEdit()
        self.start_edit.setDisplayFormat("HH:mm")
        self.start_edit.setTime(QTime(0, 0))

        self.end_edit = QTimeEdit()
        self.end_edit.setDisplayFormat("HH:mm")
        self.end_edit.setTime(QTime(23, 59))

        l_time_from = QLabel(text=session.get("msg")["main_messages"]["from"])
        lay.addWidget(l_time_from)
        lay.addWidget(self.start_edit)

        l_time_to = QLabel(text=session.get("msg")["main_messages"]["to"])
        lay.addWidget(l_time_to)
        lay.addWidget(self.end_edit)

        self.start_edit.timeChanged.connect(self._emit_range)
        self.end_edit.timeChanged.connect(self._emit_range)

    def get_time(self) -> dict | None:
        start = self.start_edit.time()
        end = self.end_edit.time()

        numeric_start_time = int(f"1{start.toString('HHmm')}00")
        numeric_end_time = int(f"1{end.toString('HHmm')}59")

        return {
            "start_time": start.toString("HH:mm"),
            "end_time": end.toString("HH:mm"),
            "numeric_start_time": numeric_start_time,
            "numeric_end_time": numeric_end_time,
            "crosses_midnight": end < start
        }

    def _emit_range(self) -> None:
        self.timeRangeChanged.emit(self.get_time())

class PaginationWidget(QWidget):
    pageChanged = Signal(int)

    def __init__(self, total_pages: int = 0, parent=None):
        super().__init__(parent)
        self._total_pages = max(1, total_pages)
        self._pending_page: int | None = None

        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(1000)
        self._debounce_timer.timeout.connect(self._flush_page_change)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)

        self.b_first = QPushButton("<<")
        self.b_first.setAccessibleName("b_operation_button_minus")
        lay.addWidget(self.b_first)
        self.b_prev = QPushButton("<")
        self.b_prev.setAccessibleName("b_operation_button_minus")
        lay.addWidget(self.b_prev)

        self.spin_page = QSpinBox()
        self.spin_page.setRange(1, self._total_pages)
        self.spin_page.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        lay.addWidget(self.spin_page)

        self.l_total_pages = QLabel(f"/ {self._total_pages}")
        lay.addWidget(self.l_total_pages)

        self.b_next = QPushButton(">")
        self.b_next.setAccessibleName("b_operation_button_plus")
        lay.addWidget(self.b_next)

        self.b_last = QPushButton(">>")
        self.b_last.setAccessibleName("b_operation_button_plus")
        lay.addWidget(self.b_last)

        self.b_first.clicked.connect(lambda: self.set_page(1))
        self.b_prev.clicked.connect(lambda: self.set_page(self.spin_page.value() - 1))
        self.b_next.clicked.connect(lambda: self.set_page(self.spin_page.value() + 1))
        self.b_last.clicked.connect(lambda: self.set_page(self._total_pages))
        self.spin_page.valueChanged.connect(self._on_spin_changed)

        self._update_buttons()

    def set_total_pages(self, total_pages: int, current_page:int | None = None) -> None:
        self._total_pages = max(1, total_pages)
        target_page = self.spin_page.value() if current_page is None else current_page
        clamped = max(1, min(target_page, self._total_pages))

        self.spin_page.blockSignals(True)
        self.spin_page.setRange(1, self._total_pages)
        self.spin_page.setValue(clamped)
        self.spin_page.blockSignals(False)

        self.l_total_pages.setText(f"/ {self._total_pages}")
        self._update_buttons()

    def set_page(self, page: int, immediate: bool = False) -> None:
        clamped = max(1, min(page, self._total_pages))
        if clamped != self.spin_page.value():
            self.spin_page.setValue(clamped)
            if immediate:
                self._debounce_timer.stop()
                self._pending_page = None
                self.pageChanged.emit(clamped)

    def get_actual_page(self) -> int:
        return self.spin_page.value()

    def _on_spin_changed(self, value: int) -> None:
        self._update_buttons()
        self._pending_page = value
        self._debounce_timer.start()

    def _update_buttons(self) -> None:
        current = self.spin_page.value()
        self.b_first.setEnabled(current > 1)
        self.b_prev.setEnabled(current > 1)
        self.b_next.setEnabled(current < self._total_pages)
        self.b_last.setEnabled(current < self._total_pages)

    def _flush_page_change(self) -> None:
        if self._pending_page is not None:
            page = self._pending_page
            self._pending_page = None
            self.pageChanged.emit(page)
