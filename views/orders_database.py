# **********************************************
# ---------------- 98 SOFTWARES ----------------
# ------------ ORDERS DATABASE VIEW ------------
# **********************************************

from PySide6.QtWidgets import QCalendarWidget, QPushButton, QHBoxLayout, QFrame, QVBoxLayout, QHeaderView, QAbstractItemView, QMessageBox
from PySide6.QtCore import Qt

# Session import
from modules.session import session

# Base window import
from views.base_window import BaseWindow

# Components import
from views.components import RangeCalendarWidget, TimeRangeWidget, ExpandedTableWidget, ExpandedLineEdit

# Database import
from modules.db import get_receipts_list

# ** Main Window **
class OrdersDatabaseWindow(BaseWindow):
    def __init__(self):
        super().__init__(title=session.get("msg")["orders_database_view"]["title"])

        # Set main layout
        self.lay = self.content_layout

        # ** Top frame **
        f_top_frame = QFrame()
        f_top_frame_lay = QHBoxLayout(f_top_frame)
        self.lay.addWidget(f_top_frame, stretch=3)

        self.c_dates_calendar = RangeCalendarWidget()
        self.c_dates_calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        f_top_frame_lay.addWidget(self.c_dates_calendar, stretch=5)

        controls_lay = QVBoxLayout()
        controls_lay.setSpacing(5)

        self.tr_time_selector = TimeRangeWidget()
        controls_lay.addWidget(self.tr_time_selector, alignment=Qt.AlignmentFlag.AlignCenter)

        self.le_generic_filter = ExpandedLineEdit()
        self.le_generic_filter.setPlaceholderText(session.get("msg")["orders_database_view"]["receipts-filter"])
        self.le_generic_filter.setAlignment(Qt.AlignmentFlag.AlignCenter)
        controls_lay.addWidget(self.le_generic_filter)

        b_query = QPushButton(session.get("msg")["main_messages"]["query"])
        b_query.setAccessibleName("b_main")
        b_query.clicked.connect(self.query_database)
        controls_lay.addWidget(b_query, alignment=Qt.AlignmentFlag.AlignCenter)

        controls_lay.addStretch()

        f_top_frame_lay.addLayout(controls_lay, stretch=5)

        # ** Bottom frame **
        f_bottom_frame = QFrame()
        f_bottom_frame_lay = QVBoxLayout(f_bottom_frame)
        self.lay.addWidget(f_bottom_frame, stretch=7)

        self.t_receipts = ExpandedTableWidget(0, 4)
        self.t_receipts.setHorizontalHeaderLabels([
            session.get("msg")["orders_database_view"]["receipt"],
            session.get("msg")["orders_database_view"]["customer-and-table"],
            session.get("msg")["orders_database_view"]["products-quantity"],
            session.get("msg")["orders_database_view"]["total"]
        ])
        header = self.t_receipts.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.t_receipts.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.t_receipts.verticalHeader().setVisible(False)
        self.t_receipts.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.t_receipts.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        f_bottom_frame_lay.addWidget(self.t_receipts, stretch=1)

    def query_database(self) -> None:
        date_range = self.c_dates_calendar.get_date_range()
        time_range = self.tr_time_selector.get_time()

        if not date_range or not time_range:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_database_view"]["date-or-time-warning"])
            error_msg.exec()
            return

        # Check if it's selected only 1 date and time crosses midnight (start time < of end time)
        if not date_range["is_single_day"] and time_range["crosses_midnight"]:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_database_view"]["date-or-time-warning"])
            error_msg.exec()
            return

        receipts_list = get_receipts_list(
            date_range["numeric_start_day"],
            date_range["numeric_end_day"],
            time_range["numeric_start_time"],
            time_range["numeric_end_time"],
            self.le_generic_filter.text()
        )

        print(receipts_list)
