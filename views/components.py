# **********************************************
# ---------------- 98 SOFTWARES ----------------
# ----------------- COMPONENTS -----------------
# **********************************************

from PySide6.QtWidgets import (QLabel, QPushButton, QSizePolicy, QLineEdit, QTextEdit, QFrame, QComboBox, QTableWidget,
                                QDialog, QVBoxLayout, QHBoxLayout, QAbstractItemView, QTableWidgetItem, QHeaderView)
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QMouseEvent

# Session import
from modules.session import session

class WrappedLabel(QLabel):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)

        # Enable word wrap
        self.setWordWrap(True)

        # Enable expand to occupy all the space neccessary
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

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
        b_cancel.setAccessibleName("b_main")
        b_cancel.clicked.connect(self.reject)
        b_layout.addWidget(b_cancel)

        layout.addLayout(b_layout)

    def get_text(self) -> str:
        return self.le_input.text()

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
