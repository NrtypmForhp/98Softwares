# **********************************************
# ---------------- 98 SOFTWARES ----------------
# ------------ ORDERS DATABASE VIEW ------------
# **********************************************

from PySide6.QtWidgets import QCalendarWidget, QPushButton, QHBoxLayout, QFrame, QVBoxLayout, QHeaderView, QAbstractItemView, QMessageBox, QTableWidgetItem, QMenu
from PySide6.QtCore import Qt, QPoint

# Session import
from modules.session import session

# Base window import
from views.base_window import BaseWindow

# Components import
from views.components import RangeCalendarWidget, TimeRangeWidget, ExpandedTableWidget, ExpandedLineEdit, PaginationWidget, WrappedLabel

# Database import
from modules.db import get_receipts_for_orders_database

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

        controls_lay.addSpacing(10)

        l_pages = WrappedLabel(text=session.get("msg")["main_messages"]["page"])
        l_pages.setAlignment(Qt.AlignmentFlag.AlignCenter)
        controls_lay.addWidget(l_pages)

        self.pages = PaginationWidget()
        self.pages.pageChanged.connect(self.query_database)
        controls_lay.addWidget(self.pages, alignment=Qt.AlignmentFlag.AlignCenter)

        controls_lay.addStretch()

        f_top_frame_lay.addLayout(controls_lay, stretch=5)

        # ** Bottom frame **
        f_bottom_frame = QFrame()
        f_bottom_frame_lay = QVBoxLayout(f_bottom_frame)
        self.lay.addWidget(f_bottom_frame, stretch=7)

        receipts_info_lay = QHBoxLayout()
        receipts_info_lay.setSpacing(5)

        # General info
        receipts_general_info_lay = QVBoxLayout()
        receipts_general_info_lay.setSpacing(15)

        self.l_receipts_info_title = WrappedLabel(text=session.get("msg")["orders_database_view"]["receipts-info-title"])
        self.l_receipts_info_title.setAccessibleName("l_subtitle")
        self.l_receipts_info_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        receipts_general_info_lay.addWidget(self.l_receipts_info_title)

        self.l_receipts_info = WrappedLabel()
        self.l_receipts_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        receipts_general_info_lay.addWidget(self.l_receipts_info)

        receipts_general_info_lay.addStretch()

        receipts_info_lay.addLayout(receipts_general_info_lay, stretch=2)

        # Details table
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
        self.t_receipts.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.t_receipts.customContextMenuRequested.connect(self._show_receipts_table_context_menu)
        self.t_receipts.verticalHeader().setVisible(False)
        self.t_receipts.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.t_receipts.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        receipts_info_lay.addWidget(self.t_receipts, stretch=8)

        f_bottom_frame_lay.addLayout(receipts_info_lay, stretch=1)
        f_bottom_frame_lay.addStretch()

    def _clear_receipts_table(self):
        self.t_receipts.setRowCount(0)

    def query_database(self) -> None:
        date_range = self.c_dates_calendar.get_date_range()
        time_range = self.tr_time_selector.get_time()

        if not date_range or not time_range:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_database_view"]["date-or-time-warning"])
            error_msg.exec()
            self._clear_receipts_table()
            return

        # Check if it's selected only 1 date and time crosses midnight (start time < of end time)
        if not date_range["is_single_day"] and time_range["crosses_midnight"]:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_database_view"]["date-or-time-warning"])
            error_msg.exec()
            self._clear_receipts_table()
            return

        receipts = get_receipts_for_orders_database(
            date_range["numeric_start_day"],
            date_range["numeric_end_day"],
            time_range["numeric_start_time"],
            time_range["numeric_end_time"],
            self.le_generic_filter.text(),
            self.pages.get_actual_page()
        )

        # Set pages widget total pages
        self.pages.set_total_pages(receipts["total_pages"])

        # Set receipts info
        if receipts["receipts_info"]:
            receipts_info = f"{session.get('msg')['orders_database_view']['receipts-quantity']}: {receipts['receipts_info']['receipts_count']}\n"
            receipts_info += f"{session.get('msg')['orders_view']['grand-total']}: {receipts['receipts_info']['grand_total']:.2f}\n"
            receipts_info += f"{session.get('msg')['orders_view']['average-revenue']}: {receipts['receipts_info']['average_revenue']:.2f}\n\n"
            for product_total in receipts["receipts_info"]["products_total"]:
                receipts_info += f"{product_total['product']} x{product_total['quantity']:g}: {product_total['grand_total']:.2f}\n"
            self.l_receipts_info.setText(receipts_info)

        else: self.l_receipts_info.setText("")

        self._clear_receipts_table()
        row = 0

        # Add receipts to table
        for receipt in receipts["receipts_list"]:
            number_and_date_item = QTableWidgetItem(f"{receipt['number']}\n{receipt['date_and_time']}")
            customer_table_item = QTableWidgetItem(receipt["customer_and_table"])
            products_count_item = QTableWidgetItem(f"{receipt["products_count"]}")
            grand_total_item = QTableWidgetItem(receipt["grand_total"])

            self.t_receipts.insertRow(row)

            self.t_receipts.setItem(row, 0, number_and_date_item)
            self.t_receipts.setItem(row, 1, customer_table_item)
            self.t_receipts.setItem(row, 2, products_count_item)
            self.t_receipts.setItem(row, 3, grand_total_item)

            row += 1

    def _show_receipts_table_context_menu(self, pos: QPoint):
        index = self.t_receipts.indexAt(pos)
        row = index.row()
        if row < 0:
            return

        context_menu = QMenu(self.t_receipts)
        show_receipt_details_action = context_menu.addAction(session.get("msg")["orders_database_view"]["show-receipt-details"])

        chosen_action = context_menu.exec(self.t_receipts.viewport().mapToGlobal(pos))

        if chosen_action == show_receipt_details_action:
            pass
