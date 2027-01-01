# **********************************************
# ---------------- 98 SOFTWARES ----------------
# ---------------- ORDERS VIEW -----------------
# **********************************************

from PySide6.QtWidgets import (QVBoxLayout, QHBoxLayout, QGridLayout, QFrame, QLabel, QLineEdit, QPushButton, QMessageBox, QHeaderView, QTableWidgetItem,
                                QAbstractItemView, QMenu, QWidget, QCheckBox)
from PySide6.QtGui import QPixmap, QColor, QBrush, QFont
from PySide6.QtCore import Qt, QTimer, Signal, QPoint
import os, copy
from datetime import datetime

# Base window import
from views.base_window import BaseWindow

# Base dialog import
from views.base_dialog import BaseDialog

# Session import
from modules.session import session

# Database import
from modules.db import (load_categories, insert_modify_product, load_products, delete_product, reorder_products, get_receipts_count, save_receipt, cash_closing,
                        get_total_shift, _get_current_db)

# Components import
from views.components import WrappedLabel, NonScrollingComboBox, ExpandedLineEdit, ReorderableTableWidget, ExpandedTableWidget

# Constants import
from modules.constants import PICTURES_DIRECTORY

# Modules import
from modules.printing import print_receipt, _format_receipt_text_for_thermal_printing, _format_order_text_for_thermal_printing
from modules.threads_manager import threads_manager

# ** Create or modify product
class CreateModifyProduct(BaseDialog):
    final_product = Signal(dict)

    def __init__(self, product_data:dict={}, parent=None):
        super().__init__(title=session.get("msg")["orders_view"]["create-modify-product"])

        self.setMinimumSize(900, 700)

        # Define max additions
        self.max_additions = 10

        # Set main layout
        self.lay = self.content_layout

        l_category = WrappedLabel(text=session.get("msg")["orders_view"]["product-category-description"])
        l_category.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(l_category)

        self.le_product_category = ExpandedLineEdit()
        self.le_product_category.setText(product_data.get("category", ""))
        self.le_product_category.setPlaceholderText(session.get("msg")["orders_view"]["product-category"])
        self.le_product_category.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.le_product_category)

        self.c_auto_order_category = QCheckBox()
        auto_order_category = True if product_data.get("auto_order_category", "no") == "yes" else False
        self.c_auto_order_category.setChecked(auto_order_category)
        self.c_auto_order_category.setText(session.get("msg")["orders_view"]["product-auto-order-category"])
        self.lay.addWidget(self.c_auto_order_category, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lay.addSpacing(10)

        l_name_description = WrappedLabel(text=session.get("msg")["orders_view"]["product-name-description"])
        l_name_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(l_name_description)

        self.le_product_name = ExpandedLineEdit()
        self.le_product_name.setText(product_data.get("name", ""))
        self.le_product_name.setPlaceholderText(session.get("msg")["orders_view"]["product-name"])
        self.le_product_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.le_product_name)

        self.lay.addSpacing(10)

        l_product_price = WrappedLabel(text=session.get("msg")["orders_view"]["product-price-description"])
        l_product_price.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(l_product_price)

        self.le_product_price = ExpandedLineEdit()
        if product_data.get("price", "") != "":
            product_price = f"{float(product_data['price']):.2f}"
        else: product_price = ""
        self.le_product_price.setText(product_price)
        self.le_product_price.setPlaceholderText(session.get("msg")["orders_view"]["product-price"])
        self.le_product_price.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.le_product_price)

        self.lay.addSpacing(10)

        l_product_additions = WrappedLabel(text=session.get("msg")["orders_view"]["product-additions"])
        l_product_additions.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(l_product_additions)

        b_new_addition = QPushButton(session.get("msg")["orders_view"]["new-addition"])
        b_new_addition.setAccessibleName("b_main")
        b_new_addition.clicked.connect(self.add_addition_row)
        self.lay.addWidget(b_new_addition, alignment=Qt.AlignmentFlag.AlignCenter)

        self.t_product_additions = ReorderableTableWidget(0, 2)
        self.t_product_additions.setHorizontalHeaderLabels([
            session.get("msg")["orders_view"]["addition"],
            session.get("msg")["orders_view"]["product-price"]
        ])
        self.t_product_additions.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.t_product_additions.setEditTriggers(
            QAbstractItemView.EditTrigger.CurrentChanged
            | QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        self.t_product_additions.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.t_product_additions.customContextMenuRequested.connect(self._show_addition_context_menu)
        self.t_product_additions.verticalHeader().setVisible(False)
        additions = product_data.get("additions", [])
        self.add_additions(additions)
        self.lay.addWidget(self.t_product_additions)
        self._update_additions_table_height()

        self.lay.addSpacing(10)

        b_create_modify_product = QPushButton(session.get("msg")["main_messages"]["create-modify"])
        b_create_modify_product.setAccessibleName("b_main")
        b_create_modify_product.clicked.connect(self.create_modify_product)
        self.lay.addWidget(b_create_modify_product, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lay.addStretch() # Push widgets up

    def _update_additions_table_height(self):
        header_h = self.t_product_additions.horizontalHeader().height() or 32
        rows = self.t_product_additions.rowCount()
        row_h = self.t_product_additions.verticalHeader().defaultSectionSize() or 32
        visible = max(2, rows)
        total_height = header_h + (visible * row_h) + 8
        self.t_product_additions.setMinimumHeight(total_height)

    def add_addition_row(self, addition:str="", price:float=0.0):
        row = self.t_product_additions.rowCount()
        if row >= self.max_additions:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_view"]["max-additions-reached-warning"])
            error_msg.exec()
            return
        self.t_product_additions.insertRow(row)

        item_addition = QTableWidgetItem(addition)
        price_addition = QTableWidgetItem(f"{price:.2f}")

        self.t_product_additions.setItem(row, 0, item_addition)
        self.t_product_additions.setItem(row, 1, price_addition)

        self._update_additions_table_height()

    def add_additions(self, additions:list):
        # Add additions to the table (normally when modify context menu is clicked)
        if not additions: return

        for addition in additions:
            self.add_addition_row(addition["addition"], addition["price"])

    def _show_addition_context_menu(self, pos: QPoint):
        index = self.t_product_additions.indexAt(pos)
        row = index.row()
        if row < 0:
            return

        context_menu = QMenu(self.t_product_additions)
        delete_action = context_menu.addAction(session.get("msg")["main_messages"]["delete"])

        chosen_action = context_menu.exec(self.t_product_additions.viewport().mapToGlobal(pos))
        if chosen_action == delete_action:
            self._remove_addition_row(row)

    def _remove_addition_row(self, row:int):
        if 0 <= row < self.t_product_additions.rowCount():
            self.t_product_additions.removeRow(row)
            self._update_additions_table_height()

    def create_modify_product(self):
        # Get product category, name and price
        product_category = self.le_product_category.text().upper().strip()
        product_name = self.le_product_name.text().upper().strip()
        product_price = self.le_product_price.text().replace(" ", "").replace(",", ".")
        product_auto_order_category = "no" if self.c_auto_order_category.isChecked() == False else "yes"

        # Check category, name and price

        if not product_category:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_view"]["product-category-warning"])
            error_msg.exec()
            return

        if not product_name:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_view"]["product-name-warning"])
            error_msg.exec()
            return

        if not product_price:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_view"]["product-price-warning"])
            error_msg.exec()
            return
        try:
            product_price_float = round(float(product_price), 2)
        except ValueError:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
            error_msg.setText(session.get("msg")["orders_view"]["product-price-warning"])
            error_msg.exec()
            return

        # Get and check additions
        additions = []

        if self.t_product_additions.rowCount() > 0:
            for row in range(self.t_product_additions.rowCount()):
                addition_item = self.t_product_additions.item(row, 0)
                price_item = self.t_product_additions.item(row, 1)

                addition = addition_item.text().upper().strip() if addition_item is not None else ""
                price = price_item.text().replace(" ", "").replace(",", ".") if price_item is not None else ""

                if not addition:
                    error_msg = QMessageBox(self)
                    error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
                    error_msg.setText(session.get("msg")["orders_view"]["addition-name-warning"])
                    error_msg.exec()
                    return
                if not price:
                    error_msg = QMessageBox(self)
                    error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
                    error_msg.setText(session.get("msg")["orders_view"]["addition-price-warning"])
                    error_msg.exec()
                    return
                try:
                    price_float = round(float(price), 2)
                except ValueError:
                    error_msg = QMessageBox(self)
                    error_msg.setWindowTitle(session.get("msg")["errors"]["warning"])
                    error_msg.setText(session.get("msg")["orders_view"]["addition-price-warning"])
                    error_msg.exec()
                    return

                additions.append({
                    "addition": addition,
                    "price": price_float
                })

        product_data = {
            "category": product_category,
            "name": product_name,
            "price": product_price_float,
            "additions": additions,
            "auto_order_category": product_auto_order_category
        }

        insert_modify_product(product_data)
        self.final_product.emit(product_data)
        self.close()

# ** Insert specific quantity **
class InsertSpecificQuantityWindow(BaseDialog):
    final_response = Signal(dict)

    def __init__(self, item_data:dict = {}, parent=None):
        super().__init__(title=session.get("msg")["orders_view"]["add-specific-quantity"])

        self.setMinimumSize(350, 200)

        self.item_data = item_data

        # Set main layout
        self.lay = self.content_layout

        l_quantity_description = WrappedLabel(text=session.get("msg")["orders_view"]["insert-specific-quantity-description"])
        l_quantity_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(l_quantity_description)

        self.le_quantity = ExpandedLineEdit()
        self.le_quantity.setPlaceholderText(session.get("msg")["orders_view"]["product-quantity"])
        self.le_quantity.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.le_quantity)

        self.lay.addSpacing(10)

        buttons_lay = QHBoxLayout()
        buttons_lay.setSpacing(5)
        buttons_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        b_confirm = QPushButton(session.get("msg")["main_messages"]["confirm"])
        b_confirm.setAccessibleName("b_main")
        b_confirm.clicked.connect(self.confirm_quantity)
        buttons_lay.addWidget(b_confirm)

        b_cancel = QPushButton(session.get("msg")["main_messages"]["cancel"])
        b_cancel.setAccessibleName("b_red")
        b_cancel.clicked.connect(self.close)
        buttons_lay.addWidget(b_cancel)

        self.lay.addLayout(buttons_lay)

        self.lay.addStretch()

        self.le_quantity.setFocus()

    def confirm_quantity(self):
        quantity = self.le_quantity.text().replace(" ", "").replace(",", ".")

        # Check quantity
        if quantity == "":
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
            error_msg.setText(session.get("msg")["orders_view"]["insert-specific-quantity-error"])
            error_msg.exec()
            return

        try:
            quantity_float = float(quantity)
        except ValueError:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
            error_msg.setText(session.get("msg")["orders_view"]["insert-specific-quantity-error"])
            error_msg.exec()
            return

        if quantity_float == 0:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
            error_msg.setText(session.get("msg")["orders_view"]["insert-specific-quantity-error"])
            error_msg.exec()
            return

        quantity_data = self.item_data.copy()
        quantity_data["quantity"] = quantity_float

        self.final_response.emit(quantity_data)
        self.close()

# ** Reprint Receipt Window **
class ReprintReceiptWindow(BaseDialog):
    def __init__(self, receipt_number:str, parent=None):
        super().__init__(title=session.get("msg")["orders_view"]["reprint-receipt"])

        # Global receipt data variable
        self.loaded_receipt_data = {}

        self.setMinimumSize(700, 500)

        # Set main layout
        self.lay = self.content_layout

        l_reprint_receipt_description = WrappedLabel(text=session.get("msg")["orders_view"]["reprint-receipt-description"])
        l_reprint_receipt_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(l_reprint_receipt_description)

        self.lay.addSpacing(5)

        self.le_receipt_number = ExpandedLineEdit()
        self.le_receipt_number.setPlaceholderText(session.get("msg")["orders_view"]["receipt-info"])
        self.le_receipt_number.setText(receipt_number)
        self.le_receipt_number.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.le_receipt_number)

        # Timer for line edit text changed
        self._receipt_debounce_timer = QTimer(self)
        self._receipt_debounce_timer.setSingleShot(True)
        self._receipt_debounce_timer.setInterval(1000)
        self._receipt_debounce_timer.timeout.connect(self._get_receipt_info)
        self.le_receipt_number.textChanged.connect(self._on_receipt_text_changed)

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
        self.l_receipt_products = WrappedLabel(text=session.get("msg")["orders_view"]["reprint-receipt-products"])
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
        self.t_receipt.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)

        self.lay.addWidget(self.t_receipt)

        self.lay.addSpacing(5)

        buttons_lay = QHBoxLayout()
        buttons_lay.setSpacing(5)

        b_reprint = QPushButton(session.get("msg")["orders_view"]["reprint-receipt"])
        b_reprint.setAccessibleName("b_main")
        b_reprint.clicked.connect(self.reprint_receipt)
        buttons_lay.addWidget(b_reprint, alignment=Qt.AlignmentFlag.AlignCenter)

        b_close = QPushButton(session.get("msg")["main_messages"]["close"])
        b_close.setAccessibleName("b_red")
        b_close.clicked.connect(self.close)
        buttons_lay.addWidget(b_close, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lay.addLayout(buttons_lay)

        self.lay.addStretch()

        self._get_receipt_info()

    def _on_receipt_text_changed(self, text: str):
        cleaned = text.strip()
        if not cleaned:
            self._receipt_debounce_timer.stop()
            return
        self._receipt_debounce_timer.start()

    def _get_receipt_info(self):
        receipt_number = self.le_receipt_number.text()
        threads_manager.start_thread(
            "manage_receipts",
            receipt_number,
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

    def _get_receipt_total_row_style(self) -> tuple[QColor, QColor]:
        settings = session.get("settings") or {}
        style_mode = str(settings.get("style", "dark")).strip().lower()

        # Dark style
        if style_mode == "dark":
            return QColor(253, 222, 85, 64), QColor(255, 255, 85)

        # Light style
        elif style_mode == "light":
            return QColor(10, 10, 10, 38), QColor(10, 10, 10)

        # Default dark style
        else:
            return QColor(253, 222, 85, 64), QColor(255, 255, 85)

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

            self.t_receipt.setItem(row, 0, product_name)
            self.t_receipt.setItem(row, 1, product_quantity)
            self.t_receipt.setItem(row, 2, product_total_price)

        # Add total row
        total_row = self.t_receipt.rowCount()
        total_label = QTableWidgetItem(session.get("msg")["orders_view"]["product-total-price"])
        total_price_label = QTableWidgetItem(f"{receipt_data['grand_total']:.2f}")
        self.t_receipt.insertRow(total_row)
        self.t_receipt.setSpan(total_row, 0, 1, 2)

        # Set total row color
        bg_color, fg_color = self._get_receipt_total_row_style()
        bg_brush = QBrush(bg_color)
        fg_brush = QBrush(fg_color)
        bold_font = QFont()
        bold_font.setBold(True)

        for item in (total_label, total_price_label):
            item.setBackground(bg_brush)
            item.setForeground(fg_brush)
            item.setFont(bold_font)

        # Set total
        self.t_receipt.setItem(total_row, 0, total_label)
        self.t_receipt.setItem(total_row, 2, total_price_label)

    def reprint_receipt(self) -> None:
        if not self.loaded_receipt_data: return
        receipt_text = _format_receipt_text_for_thermal_printing(self.loaded_receipt_data)
        print_receipt(receipt_text)

# ** Manage orders window **
class ManageOrdersWindow(BaseDialog):
    def __init__(self, receipt_number:str, parent=None):
        super().__init__(title=session.get("msg")["orders_view"]["manage-orders"])

        # Global order data variable
        self.loaded_order_data = {}

        self.setMinimumSize(700, 500)

        # Set main layout
        self.lay = self.content_layout

        l_manage_orders_info = WrappedLabel(text=session.get("msg")["orders_view"]["manage-orders-description"])
        l_manage_orders_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(l_manage_orders_info)

        self.lay.addSpacing(5)

        self.le_receipt_number = ExpandedLineEdit()
        self.le_receipt_number.setPlaceholderText(session.get("msg")["orders_view"]["receipt-info"])
        self.le_receipt_number.setText(receipt_number)
        self.le_receipt_number.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.le_receipt_number)

        # Timer for line edit text changed
        self._receipt_debounce_timer = QTimer(self)
        self._receipt_debounce_timer.setSingleShot(True)
        self._receipt_debounce_timer.setInterval(1000)
        self._receipt_debounce_timer.timeout.connect(self._get_receipt_info)
        self.le_receipt_number.textChanged.connect(self._on_receipt_text_changed)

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
        self.l_receipt_products = WrappedLabel(text=session.get("msg")["orders_view"]["manage-orders-receipt-product"])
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

    def _on_receipt_text_changed(self, text: str):
        cleaned = text.strip()
        if not cleaned:
            self._receipt_debounce_timer.stop()
            return
        self._receipt_debounce_timer.start()

    def _get_receipt_info(self):
        receipt_number = self.le_receipt_number.text()
        threads_manager.start_thread(
            "manage_receipts",
            receipt_number,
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
        self.loaded_order_data = receipt_data.copy()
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

    def print_order(self) -> None:
        if not self.loaded_order_data: return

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

        order_data = copy.deepcopy(self.loaded_order_data)
        order_data["products"] = selected_payloads

        order_text = _format_order_text_for_thermal_printing(order_data, "default_orders_printer")
        print_receipt(order_text, "default_orders_printer")

    def send_order(self) -> None:
        if not self.loaded_order_data: return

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

        order_data = copy.deepcopy(self.loaded_order_data)
        order_data["products"] = selected_payloads

        # !!!!!!!!!!!!!! Unfinished functions !!!!!!!!!!!!!!
        wip_msg = QMessageBox(self)
        wip_msg.setWindowTitle("WIP")
        wip_msg.setText("Work in progress!")
        wip_msg.exec()

# ** Main Window **
class OrdersWindow(BaseWindow):
    def __init__(self):
        super().__init__(title=session.get("msg")["orders_view"]["title"])

        # Global variables
        self.actual_product_table_selected_row = -1

        # Set main layout
        self.lay = self.content_layout

        # ** Main frames with specific layout **
        top_frame = QFrame()
        top_frame_lay = QHBoxLayout(top_frame)
        self.lay.addWidget(top_frame, stretch=2) # Stretch to 20% of space

        bottom_frame = QFrame()
        bottom_frame_lay = QHBoxLayout(bottom_frame)
        self.lay.addWidget(bottom_frame, stretch=8) # Stretch to 80% of space

        # ** Top Frame **

        # Logo (left side)
        l_logo = QLabel()
        picture_pixmap = QPixmap(os.path.join(PICTURES_DIRECTORY, "logo.png"))
        l_logo.setPixmap(picture_pixmap)
        l_logo.resize(picture_pixmap.width(), picture_pixmap.height())
        top_frame_lay.addWidget(l_logo)

        top_frame_lay.addStretch(1) # Absorbs the space to the right of the logo

        # Customer details (center)
        f_customer_details = QFrame()
        f_customer_details_lay = QGridLayout(f_customer_details)
        top_frame_lay.addWidget(f_customer_details)

        top_frame_lay.addStretch(1) # Absorbs the space between customer and printers

        self.le_customer_name = QLineEdit()
        self.le_customer_name.setPlaceholderText(session.get("msg")["orders_view"]["customer-name"])
        f_customer_details_lay.addWidget(self.le_customer_name, 0, 0, Qt.AlignmentFlag.AlignCenter)

        # Customer table

        l_customer_table = WrappedLabel(text=session.get("msg")["orders_view"]["customer-table-number"])
        f_customer_details_lay.addWidget(l_customer_table, 1, 0, Qt.AlignmentFlag.AlignCenter)

        table_controls_lay = QHBoxLayout()
        table_controls_lay.setSpacing(5)
        table_controls_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        b_customer_table_minus = QPushButton("-")
        b_customer_table_minus.setAccessibleName("b_operation_button_minus")
        b_customer_table_minus.clicked.connect(self.table_button_minus)
        table_controls_lay.addWidget(b_customer_table_minus)

        self.le_customer_table = QLineEdit()
        self.le_customer_table.setAccessibleName("le_operation")
        self.le_customer_table.setText("-1")
        table_controls_lay.addWidget(self.le_customer_table)

        b_customer_table_plus = QPushButton("+")
        b_customer_table_plus.setAccessibleName("b_operation_button_plus")
        b_customer_table_plus.clicked.connect(self.table_button_plus)
        table_controls_lay.addWidget(b_customer_table_plus)

        f_customer_details_lay.addLayout(table_controls_lay, 2, 0, Qt.AlignmentFlag.AlignCenter)

        # Print and save receipt (right first)
        f_print_save_receipt = QFrame()
        f_print_save_receipt_lay = QVBoxLayout(f_print_save_receipt)
        f_print_save_receipt_lay.setSpacing(5)
        top_frame_lay.addWidget(f_print_save_receipt)

        b_print_receipt = QPushButton(session.get("msg")["orders_view"]["print-receipt"])
        b_print_receipt.setAccessibleName("b_main")
        b_print_receipt.clicked.connect(self.print_receipt)
        f_print_save_receipt_lay.addWidget(b_print_receipt)

        b_save_receipt = QPushButton(session.get("msg")["orders_view"]["save-receipt"])
        b_save_receipt.setAccessibleName("b_main")
        b_save_receipt.clicked.connect(self.save_receipt)
        f_print_save_receipt_lay.addWidget(b_save_receipt)

        f_print_save_receipt_lay.addStretch() # Push widgets to the top

        # Reprint specific receipt and manage order (right third)
        f_manage_orders = QFrame()
        f_manage_orders_lay = QVBoxLayout(f_manage_orders)
        f_manage_orders_lay.setSpacing(5)
        top_frame_lay.addWidget(f_manage_orders)

        b_reprint_receipt = QPushButton(session.get("msg")["orders_view"]["reprint-receipt"])
        b_reprint_receipt.setAccessibleName("b_main")
        b_reprint_receipt.clicked.connect(self._open_reprint_receipt_dialog)
        f_manage_orders_lay.addWidget(b_reprint_receipt)

        b_manage_orders = QPushButton(session.get("msg")["orders_view"]["manage-orders"])
        b_manage_orders.setAccessibleName("b_main")
        b_manage_orders.clicked.connect(self._open_manage_orders_window)
        f_manage_orders_lay.addWidget(b_manage_orders)

        f_manage_orders_lay.addStretch() # Push widgets to the top

        # ** Bottom Frame **

        # ** Products (left side) **
        f_products = QFrame()
        f_products_lay = QVBoxLayout(f_products)
        bottom_frame_lay.addWidget(f_products, stretch=3)

        # Category
        category_lay = QHBoxLayout()
        category_lay.setSpacing(5)
        category_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.cb_category = NonScrollingComboBox()
        try:
            categories_list = load_categories()
        except Exception:
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
            error_msg.setText(session.get("msg")["errors"]["db-connection-failed"])
            error_msg.exec()
            QTimer.singleShot(0, self.close)
            return

        self.cb_category.addItems(categories_list)
        self.cb_category.currentTextChanged.connect(self.load_products_to_table)
        category_lay.addWidget(self.cb_category)

        b_new_product = QPushButton(session.get("msg")["orders_view"]["new-product"])
        b_new_product.setAccessibleName("b_main")
        b_new_product.clicked.connect(self.new_product_button)
        category_lay.addWidget(b_new_product)

        f_products_lay.addLayout(category_lay)

        f_products_lay.addSpacing(15)

        # Products table
        self.t_products = ReorderableTableWidget(0, 2)
        self.t_products.setHorizontalHeaderLabels([
            session.get("msg")["orders_view"]["product-name"],
            session.get("msg")["orders_view"]["product-price"]
        ])
        header = self.t_products.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.t_products.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.t_products.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.t_products.customContextMenuRequested.connect(self._show_products_table_context_menu)
        self.t_products.rows_reordered.connect(self._on_products_reordered)
        self.t_products.cellClicked.connect(self._on_product_clicked)
        self.t_products.cellDoubleClicked.connect(self._on_product_double_clicked)
        self.t_products.verticalHeader().setVisible(False)
        self.t_products.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.t_products.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        f_products_lay.addWidget(self.t_products, stretch=1)

        # First products load
        self.load_products_to_table()

        # ** Additions (center) **
        f_additions = QFrame()
        f_additions_lay = QVBoxLayout(f_additions)
        bottom_frame_lay.addWidget(f_additions, stretch=3)

        # Align top border to products table
        top_offset_height = category_lay.sizeHint().height() + 15
        top_spacer = QWidget()
        top_spacer.setFixedHeight(top_offset_height)
        f_additions_lay.addWidget(top_spacer)

        # Additions table
        self.t_additions = ExpandedTableWidget(0, 2)
        self.t_additions.setHorizontalHeaderLabels([
            session.get("msg")["orders_view"]["addition"],
            session.get("msg")["orders_view"]["product-price"]
        ])
        header = self.t_additions.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.t_additions.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.t_additions.verticalHeader().setVisible(False)
        self.t_additions.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.t_additions.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        f_additions_lay.addWidget(self.t_additions, stretch=1)

        # ** Receipt (right side) **
        f_receipt = QFrame()
        f_receipts_lay = QVBoxLayout(f_receipt)
        bottom_frame_lay.addWidget(f_receipt, stretch=4)

        # Receipts info
        receipts_info_lay = QHBoxLayout()
        receipts_info_lay.setSpacing(5)
        receipts_info_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        receipts_count = get_receipts_count()
        self.l_receipts_info = WrappedLabel(text=f"{session.get('msg')['orders_view']['receipt-info']}: {receipts_count[0]}/{receipts_count[1]}")
        receipts_info_lay.addWidget(self.l_receipts_info)

        b_close_cash = QPushButton(session.get("msg")["orders_view"]["cash-register-closure"])
        b_close_cash.setAccessibleName("b_red")
        b_close_cash.clicked.connect(self.close_cash)
        receipts_info_lay.addWidget(b_close_cash)

        receipts_info_lay.addSpacing(10)

        b_statistics = QPushButton(session.get("msg")["orders_view"]["receipts-statistics"])
        b_statistics.setAccessibleName("b_main")
        b_statistics.clicked.connect(self.total_shift)
        receipts_info_lay.addWidget(b_statistics)

        f_receipts_lay.addLayout(receipts_info_lay)

        f_receipts_lay.addSpacing(15)

        # Receipts table
        self.t_receipts = ExpandedTableWidget(0, 3)
        self.t_receipts.setHorizontalHeaderLabels([
            session.get("msg")["orders_view"]["product-name"],
            session.get("msg")["orders_view"]["product-quantity"],
            session.get("msg")["orders_view"]["product-total-price"]
        ])
        header = self.t_receipts.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.t_receipts.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.t_receipts.cellDoubleClicked.connect(self._remove_one_item_from_receipt_table)
        self.t_receipts.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.t_receipts.customContextMenuRequested.connect(self._remove_row_from_receipt_table)
        self.t_receipts.verticalHeader().setVisible(False)
        self.t_receipts.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.t_receipts.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        f_receipts_lay.addWidget(self.t_receipts, stretch=1)
        self._refresh_receipt_total_row() # Set default total price

    def table_button_minus(self): # Reduce the table number by 1
        table_number = self.le_customer_table.text()

        # Check if table number is a number, if not set it to -1
        try:
            int_table_number = int(table_number)
        except ValueError: return self.le_customer_table.setText("-1")

        if int_table_number < -1: return self.le_customer_table.setText("-1")
        if int_table_number > 999: return self.le_customer_table.setText("999")

        if int_table_number > -1: int_table_number -= 1

        self.le_customer_table.setText(str(int_table_number))

    def table_button_plus(self): # Add 1 to the table number
        table_number = self.le_customer_table.text()

        # Check if table number is a number, if not set it to -1
        try:
            int_table_number = int(table_number)
        except ValueError: return self.le_customer_table.setText("-1")

        if int_table_number < -1: return self.le_customer_table.setText("-1")
        if int_table_number > 999: return self.le_customer_table.setText("999")

        if int_table_number < 999: int_table_number += 1

        self.le_customer_table.setText(str(int_table_number))

    def new_product_button(self): # Press on new product button
        # Get auto order category
        auto_order_category = "no"
        sample_item = self.t_products.item(0, 0)
        if sample_item is not None:
            payload = sample_item.data(Qt.ItemDataRole.UserRole)
            auto_order_category = payload["auto_order_category"]

        product_data = {
            "category": self.cb_category.currentText(),
            "auto_order_category": auto_order_category
        }

        dialog = CreateModifyProduct(product_data=product_data)
        dialog.final_product.connect(self._on_product_created)
        dialog.exec()

    def _on_product_created(self, product_data:dict):
        category = product_data.get("category", "")

        if category:
            index = self.cb_category.findText(category, Qt.MatchFlag.MatchFixedString | Qt.MatchFlag.MatchCaseSensitive)

            if index == -1:
                self.cb_category.addItem(category)
                index = self.cb_category.count() - 1

            self.cb_category.setCurrentIndex(index)

        self.load_products_to_table()
        # Clear addition table
        self.t_additions.setRowCount(0)
        self.t_products.selectRow(-1)

    def _add_product_to_products_table(self, product:str, price:float, additions:list, auto_order_category:str):
        row = self.t_products.rowCount()
        self.t_products.insertRow(row)

        product_name = QTableWidgetItem(product)
        price_item = QTableWidgetItem(f"{price:.2f}")

        # Set datas
        product_name.setData(Qt.ItemDataRole.UserRole, {
            "price": price,
            "additions": additions,
            "auto_order_category": auto_order_category
        })

        self.t_products.setItem(row, 0, product_name)
        self.t_products.setItem(row, 1, price_item)

    def _on_product_clicked(self, row:int, column:int = 0):
        # Stop function if product is already selected
        if self.actual_product_table_selected_row == row: return

        # Clear additions table
        self.t_additions.setRowCount(0)

        # Get additions
        additions_item = self.t_products.item(row, 0)
        if additions_item is None:
            return

        payload = additions_item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(payload, dict):
            return

        additions = payload.get("additions", [])
        if not isinstance(additions, list):
            return

        for addition in additions:
            addition_row = self.t_additions.rowCount()
            self.t_additions.insertRow(addition_row)

            addition_name = QTableWidgetItem(addition["addition"])
            addition_price = QTableWidgetItem(f"+ {addition['price']:.2f}")
            price_float = float(addition.get("price", 0.0))

            # Set datas
            addition_name.setData(Qt.ItemDataRole.UserRole, {
                "price": price_float
            })

            self.t_additions.setItem(addition_row, 0, addition_name)
            self.t_additions.setItem(addition_row, 1, addition_price)

        # Set global actual selected row variable
        self.actual_product_table_selected_row = row

    def load_products_to_table(self):
        # Clear tables
        try:
            self.t_products.setRowCount(0)
            self.t_additions.setRowCount(0)
            self.actual_product_table_selected_row = -1
        except AttributeError: pass

        category = self.cb_category.currentText().strip()
        if not category:
            return

        products_list = load_products(category)

        for product_item in products_list:
            self._add_product_to_products_table(
                product_item["name"],
                product_item["price"],
                list(product_item["additions"]),
                product_item["auto_order_category"]
            )

    def _show_products_table_context_menu(self, pos: QPoint):
        index = self.t_products.indexAt(pos)
        row = index.row()
        if row < 0:
            return

        # Load addition (like left click)
        self._on_product_clicked(row)

        context_menu = QMenu(self.t_products)
        modify_action = context_menu.addAction(session.get("msg")["main_messages"]["modify"])
        add_specific_quantity = context_menu.addAction(session.get("msg")["orders_view"]["add-specific-quantity"])
        delete_action = context_menu.addAction(session.get("msg")["main_messages"]["delete"])

        chosen_action = context_menu.exec(self.t_products.viewport().mapToGlobal(pos))

        if chosen_action == modify_action:
            name_item = self.t_products.item(row, 0)
            if name_item is None:
                return

            product_name = name_item.text().strip()

            price_item = self.t_products.item(row, 1)
            if price_item is None:
                return

            price = price_item.text().strip()

            payload = name_item.data(Qt.ItemDataRole.UserRole)
            raw_additions = payload.get("additions", []) if isinstance(payload, dict) else []

            # Additions
            additions = []
            for addition in raw_additions:
                additions.append(addition)

            # Auto order category
            auto_order_category = payload.get("auto_order_category", "no")

            product_data = {
                "category": self.cb_category.currentText(),
                "name": product_name,
                "price": price,
                "additions": additions,
                "auto_order_category": auto_order_category
            }

            dialog = CreateModifyProduct(product_data=product_data)
            dialog.final_product.connect(self._on_product_created)
            dialog.exec()

        if chosen_action == add_specific_quantity:
            item_data = self._get_item_data(row)

            dialog = InsertSpecificQuantityWindow(item_data)
            dialog.final_response.connect(self._insert_specific_quantity_response)
            dialog.exec()

        if chosen_action == delete_action:
            name_item = self.t_products.item(row, 0)
            if name_item is None:
                return

            product_name = name_item.text().strip()

            delete_product(self.cb_category.currentText(), product_name)

            self.t_products.removeRow(row)

            # If it's the last product remove the category
            if self.t_products.rowCount() == 0:
                index = self.cb_category.currentIndex()
                self.cb_category.removeItem(index)

            # Clear additions table
            self.t_additions.setRowCount(0)

            # Reorder products positions
            self._on_products_reordered()

    def _on_products_reordered(self):
        category = self.cb_category.currentText().strip()
        if not category:
            return

        items_to_reorder = []
        for row in range(self.t_products.rowCount()):
            name_item = self.t_products.item(row, 0)
            if name_item is None:
                continue

            name = name_item.text().strip()
            if not name:
                continue

            items_to_reorder.append({
                "category": category,
                "name": name,
                "position": len(items_to_reorder),
            })

        if not items_to_reorder:
            return

        reorder_products(items_to_reorder)
        self.load_products_to_table()

    def _get_receipts_total_row_style(self) -> tuple[QColor, QColor]:
        settings = session.get("settings") or {}
        style_mode = str(settings.get("style", "dark")).strip().lower()

        # Dark style
        if style_mode == "dark":
            return QColor(253, 222, 85, 64), QColor(255, 255, 85)

        # Light style
        elif style_mode == "light":
            return QColor(10, 10, 10, 38), QColor(10, 10, 10)

        # Default dark style
        else:
            return QColor(253, 222, 85, 64), QColor(255, 255, 85)

    def _refresh_receipt_total_row(self) -> None:
        row_count = self.t_receipts.rowCount()

        # If rows is more than 0 remove the last row
        if row_count > 0:
            self.t_receipts.removeRow(row_count - 1)

        # Calculate grand total
        grand_total = 0.0

        if row_count - 1 > 0:
            for row in range(row_count - 1):
                price_item = self.t_receipts.item(row, 2)
                if price_item is not None:
                    item_price = float(price_item.text().replace(",", "."))
                    grand_total += item_price

        # Set default labels
        total_label = QTableWidgetItem(session.get("msg")["orders_view"]["product-total-price"])
        total_price_label = QTableWidgetItem(f"{grand_total:.2f}")

        # Get last row (total row)
        total_row = self.t_receipts.rowCount()

        # Add total row
        self.t_receipts.insertRow(total_row)
        self.t_receipts.setSpan(total_row, 0, 1, 2)

        # Set total row color
        bg_color, fg_color = self._get_receipts_total_row_style()
        bg_brush = QBrush(bg_color)
        fg_brush = QBrush(fg_color)
        bold_font = QFont()
        bold_font.setBold(True)

        for item in (total_label, total_price_label):
            item.setBackground(bg_brush)
            item.setForeground(fg_brush)
            item.setFont(bold_font)

        # Set total
        self.t_receipts.setItem(total_row, 0, total_label)
        self.t_receipts.setItem(total_row, 2, total_price_label)

    def _get_item_data(self, row:int) -> dict:
        # Get product name and auto order category
        product_name_item = self.t_products.item(row, 0)
        product_name = product_name_item.text() if product_name_item is not None else ""

        payload = product_name_item.data(Qt.ItemDataRole.UserRole) if product_name_item is not None else {}

        auto_order_category = payload.get("auto_order_category", "no")

        # Get product unit price
        unit_price_item = self.t_products.item(row, 1)
        unit_price = float(unit_price_item.text()) if unit_price_item is not None else 0.0

        # Set unit price plus additions
        unit_price_plus_additions = unit_price

        # Get product additions and add to unit price if needed
        additions = []
        if self.t_additions.rowCount() > 0:
            for addition_row in range(self.t_additions.rowCount()):
                addition_name_item = self.t_additions.item(addition_row, 0)

                # Check if row is selected
                is_row_selected = addition_name_item is not None and addition_name_item.isSelected()
                if not is_row_selected: continue

                addition_name = addition_name_item.text() if addition_name_item is not None else ""

                addition_payload = addition_name_item.data(Qt.ItemDataRole.UserRole) if addition_name_item is not None else {}
                price = float(addition_payload.get("price", "0"))

                unit_price_plus_additions += price

                additions.append({
                    "addition": addition_name,
                    "price": price
                })

        # Set item data
        item_data = {
            "product": product_name,
            "unit_price": unit_price,
            "unit_price_plus_additions": unit_price_plus_additions,
            "auto_order_category": auto_order_category,
            "additions": additions
        }

        return item_data

    def _on_product_double_clicked(self, row:int, column:int = 0) -> None:
        item_data = self._get_item_data(row)

        self._add_item_to_receipt_table(1, item_data)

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

    def _apply_receipt_row_height(self, row: int, label_text: str) -> None:
        line_count = max(1, label_text.count("\n") + 1)
        fm = self.t_receipts.fontMetrics()
        line_height = fm.lineSpacing()
        vertical_padding = 12
        row_height = max(
            self.t_receipts.verticalHeader().defaultSectionSize(),
            line_count * line_height + vertical_padding,
        )
        self.t_receipts.setRowHeight(row, row_height)

    def _add_item_to_receipt_table(self, quantity: float, item_data:dict) -> None:
        # Check if item is already present on table
        for row in range(self.t_receipts.rowCount() - 1):
            receipt_table_item = self.t_receipts.item(row, 0)
            payload = receipt_table_item.data(Qt.ItemDataRole.UserRole) if receipt_table_item is not None else {}

            if payload == item_data:
                quantity_item = self.t_receipts.item(row, 1)
                item_quantity = float(quantity_item.text()) if quantity_item is not None else 0.0

                total_quantity = item_quantity + quantity

                # If quantity is less or equal than 0 remove row from receipt table
                if total_quantity <= 0:
                    self.t_receipts.removeRow(row)
                    self._refresh_receipt_total_row()
                    return

                total_price = float(payload["unit_price_plus_additions"]) * total_quantity

                # Set new quantity and price
                quantity_text = QTableWidgetItem(f"{total_quantity:g}")
                price_text = QTableWidgetItem(f"{total_price:.2f}")
                self.t_receipts.setItem(row, 1, quantity_text)
                self.t_receipts.setItem(row, 2, price_text)

                self._refresh_receipt_total_row()
                return

        # If item is not present on table
        if quantity <= 0: return

        row = self.t_receipts.rowCount() - 1
        self.t_receipts.insertRow(row)

        total_price = float(item_data["unit_price_plus_additions"]) * quantity

        formatted_label = self._format_receipt_product_label(item_data)
        product_text = QTableWidgetItem(formatted_label)
        product_text.setTextAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        quantity_text = QTableWidgetItem(f"{quantity:g}")
        price_text = QTableWidgetItem(f"{total_price:.2f}")

        # Set row data
        product_text.setData(Qt.ItemDataRole.UserRole, item_data)

        self.t_receipts.setItem(row, 0, product_text)
        self.t_receipts.setItem(row, 1, quantity_text)
        self.t_receipts.setItem(row, 2, price_text)

        self._apply_receipt_row_height(row, formatted_label)
        self._refresh_receipt_total_row()

    def _remove_one_item_from_receipt_table(self, row:int, column:int = 0) -> None:
        if row < 0 or row == self.t_receipts.rowCount() - 1:
            return

        product_item = self.t_receipts.item(row, 0)

        item_data = product_item.data(Qt.ItemDataRole.UserRole) if product_item is not None else {}
        self._add_item_to_receipt_table(-1, item_data)

    def _remove_row_from_receipt_table(self, pos: QPoint) -> None:
        index = self.t_receipts.indexAt(pos)
        row = index.row()

        if row < 0 or row == self.t_receipts.rowCount() - 1:
            return

        self.t_receipts.removeRow(row)

        self._refresh_receipt_total_row()

    def _insert_specific_quantity_response(self, item_data:dict) -> None:
        # Parse item data
        new_item_data = item_data.copy()

        quantity = float(new_item_data["quantity"])
        new_item_data.pop("quantity")

        self._add_item_to_receipt_table(quantity, new_item_data)

    def _clear_receipt_fields(self) -> None:
        self.t_receipts.setRowCount(0)

        self._refresh_receipt_total_row()

        self.le_customer_name.setText("")
        self.le_customer_table.setText("-1")

    def _get_receipt_data(self) -> dict:
        # Check if receipt table is empty
        if self.t_receipts.rowCount() <= 1:
            return {}

        # Get customer and table number
        customer = self.le_customer_name.text().strip().title()
        table = -1
        try:
            table = int(self.le_customer_table.text().replace(" ", "").replace(",", "").replace(".", ""))
        except ValueError:
            pass

        date_now = datetime.now()
        date = date_now.strftime("%d/%m/%Y")
        numeric_date = int(date_now.strftime("%Y%m%d"))
        time = date_now.strftime("%H:%M:%S")
        numeric_time = int(f"1{date_now.strftime('%H%M%S')}")

        # Get receipt products
        products = []
        for row in range(self.t_receipts.rowCount() - 1):
            item = self.t_receipts.item(row, 0)
            quantity_item = self.t_receipts.item(row, 1)
            total_price_item = self.t_receipts.item(row, 2)

            quantity = float(quantity_item.text()) if quantity_item is not None else 0.0
            total_price = float(total_price_item.text()) if total_price_item is not None else 0.0

            item_data = item.data(Qt.ItemDataRole.UserRole) if item is not None else {}
            if item_data:
                item_data["quantity"] = quantity
                item_data["total_price"] = total_price

                products.append(item_data)

        # Get receipt grand total
        grand_total_item = self.t_receipts.item(self.t_receipts.rowCount() - 1, 2)
        grand_total = float(grand_total_item.text()) if grand_total_item is not None else 0.0

        receipts_count = get_receipts_count()
        receipt_number = int(receipts_count[0]) + 1
        progressive_receipts_number = int(receipts_count[1])

        receipt_data = {
            "date": date,
            "numeric_date": numeric_date,
            "time": time,
            "numeric_time": numeric_time,
            "customer": customer,
            "table": table,
            "products": products,
            "grand_total": grand_total,
            "receipt_number": receipt_number,
            "progressive_receipts_number": progressive_receipts_number
        }
        return receipt_data

    def save_receipt(self) -> None:
        # Check if receipt table is empty
        if self.t_receipts.rowCount() <= 1: return

        receipt_data = self._get_receipt_data()
        save_receipt(receipt_data)

        self.l_receipts_info.setText(f"{session.get('msg')['orders_view']['receipt-info']}: {receipt_data['receipt_number']}/{receipt_data['progressive_receipts_number']}")
        self._clear_receipt_fields()

    def print_receipt(self) -> None:
        # Check if receipt table is empty
        if self.t_receipts.rowCount() <= 1: return

        receipt_data = self._get_receipt_data()
        save_receipt(receipt_data)

        receipt_text = _format_receipt_text_for_thermal_printing(receipt_data)
        print_receipt(receipt_text)

        self.l_receipts_info.setText(f"{session.get('msg')['orders_view']['receipt-info']}: {receipt_data['receipt_number']}/{receipt_data['progressive_receipts_number']}")
        self._clear_receipt_fields()

    def close_cash(self) -> None:
        receipts_count = cash_closing()

        self.l_receipts_info.setText(f"{session.get('msg')['orders_view']['receipt-info']}: {receipts_count[0]}/{receipts_count[1]}")

    def total_shift(self) -> None:
        response = get_total_shift()

        self.l_receipts_info.setText(f"{session.get('msg')['orders_view']['receipt-info']}: {response['receipt_number']}/{response['progressive_receipts_number']}")

        if response["grand_total"] == 0.0:
            message = f"""
{session.get('msg')['orders_view']['struck-receipts']}: {response['receipt_number']}\n
{session.get('msg')['orders_view']['no-receipt-found']}
"""
        else:
            average_revenue = response["grand_total"] / response["receipt_number"]
            message = f"""
{session.get('msg')['orders_view']['struck-receipts']}: {response['receipt_number']}\n
{session.get('msg')['orders_view']['grand-total']}: {response['grand_total']:.2f}
{session.get('msg')['orders_view']['average-revenue']}: {average_revenue:.2f}
"""

        statistics_msg = QMessageBox(self)
        statistics_msg.setWindowTitle(session.get("msg")["orders_view"]["receipts-statistics"])
        statistics_msg.setText(message)
        statistics_msg.exec()

    def _open_reprint_receipt_dialog(self):
        receipt_number = get_receipts_count()
        dialog = ReprintReceiptWindow(f"{receipt_number[0]}/{receipt_number[1]}")
        dialog.exec()

    def _open_manage_orders_window(self):
        receipt_number = get_receipts_count()
        dialog = ManageOrdersWindow(f"{receipt_number[0]}/{receipt_number[1]}")
        dialog.exec()
