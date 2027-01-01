# **********************************************
# ---------------- 98 SOFTWARES ----------------
# ------------ ORDERS DATABASE VIEW ------------
# **********************************************

from PySide6.QtWidgets import QCalendarWidget, QPushButton, QHBoxLayout, QFrame, QVBoxLayout, QHeaderView, QAbstractItemView, QMessageBox, QTableWidgetItem, QMenu
from PySide6.QtCore import Qt, QPoint
import copy

# Session import
from modules.session import session

# Base window import
from views.base_window import BaseWindow

# Base dialog import
from views.base_dialog import BaseDialog

# Components import
from views.components import RangeCalendarWidget, TimeRangeWidget, ExpandedTableWidget, ExpandedLineEdit, PaginationWidget, WrappedLabel, ConfirmDialog

# Database import
from modules.db import get_receipts_for_orders_database, delete_receipt, delete_searched_receipts, reset_receipts_database, _get_current_db

# Modules import
from modules.printing import print_receipt, _format_receipt_text_for_thermal_printing, _format_order_text_for_thermal_printing
from modules.threads_manager import threads_manager

# ** Receipts details window **
class ReceiptsDetailsWindow(BaseDialog):
    def __init__(self, receipt_number:str, parent=None):
        super().__init__(title=session.get("msg")["orders_database_view"]["show-receipt-details"])

        # Global variables
        self.loaded_receipt_data = {}
        self.receipt_number = receipt_number

        self.setMinimumSize(700, 500)

        # Set main layout
        self.lay = self.content_layout

        l_receipt_details_info = WrappedLabel(text=session.get("msg")["orders_database_view"]["show-receipt-details"])
        l_receipt_details_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(l_receipt_details_info)

        self.lay.addSpacing(5)

        l_receipt_info = WrappedLabel(text=f"{session.get('msg')['orders_view']['receipt-info']}: {receipt_number}")
        l_receipt_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(l_receipt_info)

        self.lay.addSpacing(10)

        # Receipt info
        self.l_receipt_not_found = WrappedLabel(text=session.get("msg")["orders_view"]["reprint-receipt-not-found"])
        self.l_receipt_not_found.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_receipt_not_found)

        # Date and time
        self.l_receipt_date_time = WrappedLabel()
        self.l_receipt_date_time.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_receipt_date_time)

        self.lay.addSpacing(5)

        # Receipt customer and table
        self.l_receipt_customer = WrappedLabel()
        self.l_receipt_customer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_receipt_customer)

        self.l_receipt_table = WrappedLabel()
        self.l_receipt_table.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_receipt_table)

        self.lay.addSpacing(5)

        # Receipt products
        self.l_receipt_products = WrappedLabel(text=session.get("msg")["orders_database_view"]["receipt-details-products"])
        self.l_receipt_products.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_receipt_products)

        self.lay.addSpacing(5)

        self.t_receipt = ExpandedTableWidget(0, 3)
        self.t_receipt.setHorizontalHeaderLabels([
            session.get("msg")["orders_view"]["product-name"],
            session.get("msg")["orders_view"]["product-quantity"],
            session.get("msg")["orders_view"]["product-total-price"]
        ])
        header = self.t_receipt.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.t_receipt.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.t_receipt.verticalHeader().setVisible(False)
        self.t_receipt.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.t_receipt.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)

        self.lay.addWidget(self.t_receipt)

        self.lay.addSpacing(5)

        buttons_lay = QHBoxLayout()
        buttons_lay.setSpacing(5)

        b_reprint = QPushButton(session.get("msg")["orders_view"]["reprint-receipt"])
        b_reprint.setAccessibleName("b_main")
        b_reprint.clicked.connect(self.reprint_receipt)
        buttons_lay.addWidget(b_reprint, alignment=Qt.AlignmentFlag.AlignCenter)

        b_print_order = QPushButton(session.get("msg")["orders_view"]["print-order"])
        b_print_order.setAccessibleName("b_main")
        b_print_order.clicked.connect(self.print_order)
        buttons_lay.addWidget(b_print_order, alignment=Qt.AlignmentFlag.AlignCenter)

        b_send_order = QPushButton(session.get("msg")["orders_view"]["send-order"])
        b_send_order.setAccessibleName("b_main")
        b_send_order.clicked.connect(self.send_order)
        buttons_lay.addWidget(b_send_order, alignment=Qt.AlignmentFlag.AlignCenter)

        b_close = QPushButton(session.get("msg")["main_messages"]["close"])
        b_close.setAccessibleName("b_red")
        b_close.clicked.connect(self.close)
        buttons_lay.addWidget(b_close, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lay.addLayout(buttons_lay)

        self.lay.addStretch()
        self._get_receipt_info()

    def _get_receipt_info(self):
        threads_manager.start_thread(
            "manage_receipts",
            self.receipt_number,
            replace_if_running=True,
            on_success=self._on_receipt_loaded
        )

    def _format_receipt_product_label(self, item_data: dict) -> str:
        product_name = str(item_data.get("product", "")).strip()
        additions = item_data.get("additions") or []

        if not additions:
            return product_name

        lines = [product_name]
        for add in additions:
            add_name = str(add.get("addition", "")).strip()
            if add_name:
                lines.append(f"• {add_name} (+{float(add.get('price', 0.0)):.2f})")

        return "\n".join(lines)

    def _on_receipt_loaded(self, receipt_data:dict) -> None:
        self.loaded_receipt_data = receipt_data.copy()
        if not receipt_data:
            self.l_receipt_not_found.show()
            self.l_receipt_date_time.hide()
            self.l_receipt_customer.hide()
            self.l_receipt_table.hide()
            self.l_receipt_products.hide()
            self.t_receipt.hide()
            return

        self.l_receipt_not_found.hide()
        self.l_receipt_products.show()
        self.t_receipt.show()
        self.t_receipt.setRowCount(0)

        # Get date and time
        date_time = f"{receipt_data['date']} - {receipt_data['time']}"
        self.l_receipt_date_time.show()
        self.l_receipt_date_time.setText(date_time)

        # Get Customer and Table
        if receipt_data["customer"]:
            customer = f"{session.get('msg')['orders_view']['customer-name']}: {receipt_data['customer']}"
            self.l_receipt_customer.show()
            self.l_receipt_customer.setText(customer)
        else: self.l_receipt_customer.hide()

        if receipt_data["table"] != -1:
            table = f"{session.get('msg')['orders_view']['customer-table-number']}: {receipt_data['table']}"
            self.l_receipt_table.show()
            self.l_receipt_table.setText(table)
        else: self.l_receipt_table.hide()

        # Set products table
        for product in receipt_data["products"]:
            row = self.t_receipt.rowCount()
            self.t_receipt.insertRow(row)
            product_name = QTableWidgetItem(self._format_receipt_product_label(product))
            product_quantity = QTableWidgetItem(f"{product['quantity']:g}")
            product_total_price = QTableWidgetItem(f"{product['total_price']:.2f}")

            product_name.setData(Qt.ItemDataRole.UserRole, product)

            self.t_receipt.setItem(row, 0, product_name)
            self.t_receipt.setItem(row, 1, product_quantity)
            self.t_receipt.setItem(row, 2, product_total_price)

            if product["auto_order_category"] == "yes": self.t_receipt.selectRow(row)

    def reprint_receipt(self) -> None:
        if not self.loaded_receipt_data: return
        receipt_text = _format_receipt_text_for_thermal_printing(self.loaded_receipt_data)
        print_receipt(receipt_text)

    def print_order(self) -> None:
        if not self.loaded_receipt_data: return

        # Remove non selected products
        selected_payloads = []
        selected_rows = set()

        for row in range(self.t_receipt.rowCount()):
            product_item = self.t_receipt.item(row, 0)
            if product_item is not None and product_item.isSelected():
                selected_rows.add(row)
                payload = product_item.data(Qt.ItemDataRole.UserRole)
                if payload is not None:
                    selected_payloads.append(payload)

        if not selected_payloads:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
            error_msg.setText(session.get("msg")["orders_view"]["manage-orders-receipt-selection-warning"])
            error_msg.exec()
            return

        receipt_data = copy.deepcopy(self.loaded_receipt_data)
        receipt_data["products"] = selected_payloads

        order_text = _format_order_text_for_thermal_printing(receipt_data, "default_orders_printer")
        print_receipt(order_text, "default_orders_printer")

    def send_order(self) -> None:
        if not self.loaded_receipt_data: return

        db, is_local = _get_current_db()
        if is_local:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["errors"]["no-local-database-allowed"])
            error_msg.exec()
            return

        # Remove non selected products
        selected_payloads = []
        selected_rows = set()

        for row in range(self.t_receipt.rowCount()):
            product_item = self.t_receipt.item(row, 0)
            if product_item is not None and product_item.isSelected():
                selected_rows.add(row)
                payload = product_item.data(Qt.ItemDataRole.UserRole)
                if payload is not None:
                    selected_payloads.append(payload)

        if not selected_payloads:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
            error_msg.setText(session.get("msg")["orders_view"]["manage-orders-receipt-selection-warning"])
            error_msg.exec()
            return

        receipt_data = copy.deepcopy(self.loaded_receipt_data)
        receipt_data["products"] = selected_payloads

        # !!!!!!!!!!!!!! Unfinished functions !!!!!!!!!!!!!!
        wip_msg = QMessageBox(self)
        wip_msg.setWindowTitle("WIP")
        wip_msg.setText("Work in progress!")
        wip_msg.exec()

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

        controls_lay.addSpacing(10)

        # Warning zone
        l_warning_zone_description = WrappedLabel(text=session.get("msg")["orders_database_view"]["warning-zone-description"])
        l_warning_zone_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        controls_lay.addWidget(l_warning_zone_description)

        warning_zone_buttons_lay = QHBoxLayout()
        warning_zone_buttons_lay.setSpacing(5)

        b_delete_searched_receipts = QPushButton(session.get("msg")["orders_database_view"]["delete-searched-receipts"])
        b_delete_searched_receipts.setAccessibleName("b_red")
        b_delete_searched_receipts.clicked.connect(self._delete_searched_receipts_confirm_dialog)
        warning_zone_buttons_lay.addWidget(b_delete_searched_receipts, alignment=Qt.AlignmentFlag.AlignCenter)

        b_reset_receipts_database = QPushButton(session.get("msg")["orders_database_view"]["reset-receipts-database"])
        b_reset_receipts_database.setAccessibleName("b_red")
        b_reset_receipts_database.clicked.connect(self._reset_receipts_database_confirm_dialog)
        warning_zone_buttons_lay.addWidget(b_reset_receipts_database, alignment=Qt.AlignmentFlag.AlignCenter)

        controls_lay.addLayout(warning_zone_buttons_lay)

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
        self.t_receipts.cellDoubleClicked.connect(self._on_receipts_table_cell_double_clicked)
        self.t_receipts.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.t_receipts.customContextMenuRequested.connect(self._show_receipts_table_context_menu)
        self.t_receipts.verticalHeader().setVisible(False)
        self.t_receipts.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.t_receipts.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        receipts_info_lay.addWidget(self.t_receipts, stretch=8)

        f_bottom_frame_lay.addLayout(receipts_info_lay, stretch=1)
        f_bottom_frame_lay.addStretch()

    def _clear_receipts_info(self):
        self.t_receipts.setRowCount(0)
        self.l_receipts_info.setText("")

    def query_database(self) -> None:
        date_range = self.c_dates_calendar.get_date_range()
        time_range = self.tr_time_selector.get_time()

        # Clear old data
        self._clear_receipts_info()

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

        receipts = get_receipts_for_orders_database(
            date_range["numeric_start_day"],
            date_range["numeric_end_day"],
            time_range["numeric_start_time"],
            time_range["numeric_end_time"],
            self.le_generic_filter.text(),
            self.pages.get_actual_page()
        )

        if not receipts["receipts_info"]:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_database_view"]["no-receipts-found"])
            error_msg.exec()
            return

        # Set pages widget total pages
        self.pages.set_total_pages(receipts["total_pages"])

        # Set receipts info
        receipts_info = f"{session.get('msg')['orders_database_view']['receipts-quantity']}: {receipts['receipts_info']['receipts_count']}\n"
        receipts_info += f"{session.get('msg')['orders_view']['grand-total']}: {receipts['receipts_info']['grand_total']:.2f}\n"
        receipts_info += f"{session.get('msg')['orders_view']['average-revenue']}: {receipts['receipts_info']['average_revenue']:.2f}\n\n"
        for product_total in receipts["receipts_info"]["products_total"]:
            receipts_info += f"{product_total['product']} x{product_total['quantity']:g}: {product_total['grand_total']:.2f}\n"
        self.l_receipts_info.setText(receipts_info)

        row = 0

        # Add receipts to table
        for receipt in receipts["receipts_list"]:
            number_and_date_item = QTableWidgetItem(f"{receipt['number']}\n{receipt['date_and_time']}")
            number_and_date_item.setData(Qt.ItemDataRole.UserRole, {
                "number": receipt["number"]
            })
            customer_table_item = QTableWidgetItem(receipt["customer_and_table"])
            products_count_item = QTableWidgetItem(f"{receipt["products_count"]}")
            grand_total_item = QTableWidgetItem(receipt["grand_total"])

            self.t_receipts.insertRow(row)

            self.t_receipts.setItem(row, 0, number_and_date_item)
            self.t_receipts.setItem(row, 1, customer_table_item)
            self.t_receipts.setItem(row, 2, products_count_item)
            self.t_receipts.setItem(row, 3, grand_total_item)

            row += 1

    def _show_receipt_detail(self, receipt_number:str) -> None:
        dialog = ReceiptsDetailsWindow(receipt_number)
        dialog.exec()

    def _on_receipts_table_cell_double_clicked(self, row:int, column:int = 0) -> None:
        if row < 0: return

        number_and_date_item = self.t_receipts.item(row, 0)

        receipt_data = number_and_date_item.data(Qt.ItemDataRole.UserRole) if number_and_date_item is not None else {}
        receipt_number = receipt_data.get("number", "1/1")

        self._show_receipt_detail(receipt_number)

    def _delete_receipt(self, receipt_number:str) -> None:
        delete_receipt(receipt_number)
        # Query database again
        self.query_database()

    def _show_receipts_table_context_menu(self, pos: QPoint):
        index = self.t_receipts.indexAt(pos)
        row = index.row()
        if row < 0:
            return

        number_and_date_item = self.t_receipts.item(row, 0)

        receipt_data = number_and_date_item.data(Qt.ItemDataRole.UserRole) if number_and_date_item is not None else {}
        receipt_number = receipt_data.get("number", "1/1")

        context_menu = QMenu(self.t_receipts)
        show_receipt_details_action = context_menu.addAction(session.get("msg")["orders_database_view"]["show-receipt-details"])
        delete_action = context_menu.addAction(session.get("msg")["main_messages"]["delete"])

        chosen_action = context_menu.exec(self.t_receipts.viewport().mapToGlobal(pos))

        if chosen_action == show_receipt_details_action:
            self._show_receipt_detail(receipt_number)

        if chosen_action == delete_action:
            confirm_dialog = ConfirmDialog(
                session.get("msg")["errors"]["warning"],
                session.get("msg")["orders_database_view"]["delete-receipt-warning"],
                parent=self
            )
            confirm_dialog.accepted.connect(lambda: self._delete_receipt(receipt_number))
            confirm_dialog.exec()

    def _delete_searched_receipts_confirm_dialog(self) -> None:
        confirm_dialog = ConfirmDialog(
            session.get("msg")["errors"]["warning"],
            session.get("msg")["orders_database_view"]["delete-searched-receipts-description"],
            parent=self
        )
        confirm_dialog.accepted.connect(self._delete_searched_receipts)
        confirm_dialog.exec()

    def _delete_searched_receipts(self) -> None:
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

        delete_searched_receipts(
            date_range["numeric_start_day"],
            date_range["numeric_end_day"],
            time_range["numeric_start_time"],
            time_range["numeric_end_time"],
            self.le_generic_filter.text()
        )

        self._clear_receipts_info()

    def _reset_receipts_database_confirm_dialog(self) -> None:
        confirm_dialog = ConfirmDialog(
            session.get("msg")["errors"]["warning"],
            session.get("msg")["orders_database_view"]["reset-receipts-database-description"],
            parent=self
        )
        confirm_dialog.accepted.connect(self._reset_receipts_database)
        confirm_dialog.exec()

    def _reset_receipts_database(self) -> None:
        reset_receipts_database()
        self._clear_receipts_info()
