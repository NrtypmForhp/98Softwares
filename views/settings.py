# **********************************************
# ---------------- 98 SOFTWARES ----------------
# --------------- SETTINGS VIEW ----------------
# **********************************************

from PySide6.QtWidgets import QPushButton, QLineEdit, QMessageBox, QApplication, QCheckBox
from PySide6.QtCore import Qt, QProcess, QTimer, QCoreApplication
import os, sys
from pathlib import Path

# Base window import
from views.base_window import BaseWindow

# Components import
from views.components import WrappedLabel, ExpandedLineEdit, ExpandedTextEdit, NonScrollingComboBox

# Windows Manager import
from modules.windows_manager import windows_manager

# Session import
from modules.session import session

# Modules import
from modules.main import get_printers_dict
from modules.db import write_settings
from modules.threads_manager import threads_manager

# Constants import
from modules.constants import MESSAGES_DIRECTORY, STYLES_DIRECTORY

class SettingsWindow(BaseWindow):
    def __init__(self):
        super().__init__(title=session.get("msg")["settings"]["title"])

        # Set main layout
        self.lay = self.content_layout

        # Style
        self.l_style = WrappedLabel(text=session.get("msg")["settings"]["style"])
        self.l_style.setAccessibleName("l_title")
        self.l_style.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_style)

        self.l_style_description = WrappedLabel(text=session.get("msg")["settings"]["style-description"])
        self.l_style_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_style_description)

        self.cb_styles = NonScrollingComboBox()
        # Get styles
        styles_list = os.listdir(STYLES_DIRECTORY)

        # Remove .txt
        new_styles_list = [style.replace(".txt", "") for style in styles_list]

        new_styles_list.sort()

        self.cb_styles.addItems(new_styles_list)
        if "style" in session.get("settings") and session.get("settings")["style"] in new_styles_list:
            self.cb_styles.setCurrentText(session.get("settings")["style"])
        self.lay.addWidget(self.cb_styles, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lay.addSpacing(20)

        # Language
        self.l_language = WrappedLabel(text=session.get("msg")["settings"]["language"])
        self.l_language.setAccessibleName("l_title")
        self.l_language.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_language)

        self.cb_language = NonScrollingComboBox()
        # Get languages
        languages_list = os.listdir(MESSAGES_DIRECTORY)
        languages_list.sort()
        self.cb_language.addItems(languages_list)
        if session.get("settings")["language"] in languages_list:
            self.cb_language.setCurrentText(session.get("settings")["language"])
        self.cb_language.currentTextChanged.connect(self.language_change)
        self.lay.addWidget(self.cb_language, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lay.addSpacing(20)

        # Header
        self.l_header_title = WrappedLabel(text=session.get("msg")["settings"]["header-title"])
        self.l_header_title.setAccessibleName("l_title")
        self.l_header_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_header_title)

        self.l_header_description = WrappedLabel(text=session.get("msg")["settings"]["header-description"])
        self.l_header_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_header_description)

        self.te_header = ExpandedTextEdit()
        if "header" in session.get("settings"):
            self.te_header.setText(session.get("settings")["header"])
        self.te_header.setPlaceholderText(session.get("msg")["settings"]["header-title"])
        self.lay.addWidget(self.te_header)

        self.lay.addSpacing(20)

        # Database connection
        self.l_db_connection_title = WrappedLabel(text=session.get("msg")["settings"]["database-connection-title"])
        self.l_db_connection_title.setAccessibleName("l_title")
        self.l_db_connection_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_db_connection_title)

        self.l_db_connection_description = WrappedLabel(text=session.get("msg")["settings"]["database-connection-description"])
        self.l_db_connection_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_db_connection_description)

        self.l_db_connection_local_warning = WrappedLabel(text=session.get("msg")["settings"]["database-connection-local-warning"])
        self.l_db_connection_local_warning.setAccessibleName("red")
        self.l_db_connection_local_warning.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_db_connection_local_warning)

        self.le_db_connection = ExpandedLineEdit()
        if "db_connection" in session.get("settings"):
            self.le_db_connection.setText(session.get("settings")["db_connection"])
        self.le_db_connection.setPlaceholderText(session.get("msg")["settings"]["database-connection-title"])
        self.lay.addWidget(self.le_db_connection)

        self.lay.addSpacing(20)

        # Default printer selection
        self.printers_dict = get_printers_dict()
        printers_list = []
        for printer in self.printers_dict:
            printers_list.append(self.printers_dict[printer])

        self.l_default_printer_title = WrappedLabel(text=session.get("msg")["settings"]["default-printer-title"])
        self.l_default_printer_title.setAccessibleName("l_title")
        self.l_default_printer_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_default_printer_title)

        self.l_default_printer_selection_description = WrappedLabel(text=session.get("msg")["settings"]["default-printer-selection-description"])
        self.l_default_printer_selection_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_default_printer_selection_description)

        self.cb_printers_list = NonScrollingComboBox()
        self.cb_printers_list.addItem("") # First item blank
        self.cb_printers_list.addItems(printers_list)
        if "default_printer" in session.get("settings") and session.get("settings")["default_printer"] in printers_list:
            self.cb_printers_list.setCurrentText(session.get("settings")["default_printer"])
        self.lay.addWidget(self.cb_printers_list, alignment=Qt.AlignmentFlag.AlignCenter)

        # Printer paper width
        self.l_default_printer_paper_width_description = WrappedLabel(text=session.get("msg")["settings"]["default-printer-paper-width-description"])
        self.l_default_printer_paper_width_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_default_printer_paper_width_description)

        self.le_default_printer_paper_width = QLineEdit()
        if "default_printer_paper_width" in session.get("settings") and session.get("settings")["default_printer_paper_width"] != 0:
            self.le_default_printer_paper_width.setText(str(session.get("settings")["default_printer_paper_width"]))
        self.le_default_printer_paper_width.setPlaceholderText(session.get("msg")["settings"]["default-printer-paper-width-placeholder"])
        self.lay.addWidget(self.le_default_printer_paper_width, alignment=Qt.AlignmentFlag.AlignCenter)

        # Autocut
        self.c_default_printer_autocut = QCheckBox()
        if "default_printer_autocut" in session.get("settings") and session.get("settings")["default_printer_autocut"] == "yes":
            self.c_default_printer_autocut.setChecked(True)
        self.c_default_printer_autocut.setText(session.get("msg")["settings"]["default-printer-autocut-description"])
        self.lay.addWidget(self.c_default_printer_autocut, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lay.addSpacing(20)

        # Default printer for orders
        self.l_default_orders_printer_title = WrappedLabel(text=session.get("msg")["settings"]["default-printer-for-orders-title"])
        self.l_default_orders_printer_title.setAccessibleName("l_title")
        self.l_default_orders_printer_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_default_orders_printer_title)

        self.l_default_orders_printer_selection_description = WrappedLabel(text=session.get("msg")["settings"]["default-printer-for-orders-selection-description"])
        self.l_default_orders_printer_selection_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_default_orders_printer_selection_description)

        self.cb_orders_printers_list = NonScrollingComboBox()
        self.cb_orders_printers_list.addItem("") # First item blank
        self.cb_orders_printers_list.addItems(printers_list)
        if "default_orders_printer" in session.get("settings") and session.get("settings")["default_orders_printer"] in printers_list:
            self.cb_orders_printers_list.setCurrentText(session.get("settings")["default_orders_printer"])
        self.lay.addWidget(self.cb_orders_printers_list, alignment=Qt.AlignmentFlag.AlignCenter)

        # Printer paper width
        self.l_default_orders_printer_paper_width_description = WrappedLabel(text=session.get("msg")["settings"]["default-printer-paper-width-description"])
        self.l_default_orders_printer_paper_width_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_default_orders_printer_paper_width_description)

        self.le_default_orders_printer_paper_width = QLineEdit()
        if "default_orders_printer_paper_width" in session.get("settings") and session.get("settings")["default_orders_printer_paper_width"] != 0:
            self.le_default_orders_printer_paper_width.setText(str(session.get("settings")["default_orders_printer_paper_width"]))
        self.le_default_orders_printer_paper_width.setPlaceholderText(session.get("msg")["settings"]["default-printer-paper-width-placeholder"])
        self.lay.addWidget(self.le_default_orders_printer_paper_width, alignment=Qt.AlignmentFlag.AlignCenter)

        # Autocut
        self.c_default_orders_printer_autocut = QCheckBox()
        if "default_orders_printer_autocut" in session.get("settings") and session.get("settings")["default_orders_printer_autocut"] == "yes":
            self.c_default_orders_printer_autocut.setChecked(True)
        self.c_default_orders_printer_autocut.setText(session.get("msg")["settings"]["default-printer-autocut-description"])
        self.lay.addWidget(self.c_default_orders_printer_autocut, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lay.addSpacing(20)

        # Confirm button
        self.l_confirm_restart_warning = WrappedLabel(text=session.get("msg")["settings"]["confirm-restart-warning"])
        self.l_confirm_restart_warning.setAccessibleName("red")
        self.l_confirm_restart_warning.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lay.addWidget(self.l_confirm_restart_warning)

        self.b_confirm = QPushButton(session.get("msg")["main_messages"]["confirm"])
        self.b_confirm.setAccessibleName("b_main")
        self.b_confirm.clicked.connect(self.confirm)
        self.lay.addWidget(self.b_confirm, alignment=Qt.AlignmentFlag.AlignCenter)

        # Add a flexible space under all the widgets, to push they up
        self.lay.addStretch()

    # When language change
    def language_change(self):
        from modules.files_handle import load_messages

        session.set_dict_value("settings", "language", self.cb_language.currentText().lower())
        load_messages() # Reload messages

        self.l_style.setText(session.get("msg")["settings"]["style"])
        self.l_style_description.setText(session.get("msg")["settings"]["style-description"])
        self.l_language.setText(session.get("msg")["settings"]["language"])
        self.l_header_title.setText(session.get("msg")["settings"]["header-title"])
        self.l_header_description.setText(session.get("msg")["settings"]["header-description"])
        self.te_header.setPlaceholderText(session.get("msg")["settings"]["header-title"])
        self.l_db_connection_title.setText(session.get("msg")["settings"]["database-connection-title"])
        self.l_db_connection_description.setText(session.get("msg")["settings"]["database-connection-description"])
        self.l_db_connection_local_warning.setText(session.get("msg")["settings"]["database-connection-local-warning"])
        self.le_db_connection.setPlaceholderText(session.get("msg")["settings"]["database-connection-title"])
        self.l_default_printer_title.setText(session.get("msg")["settings"]["default-printer-title"])
        self.l_default_printer_selection_description.setText(session.get("msg")["settings"]["default-printer-selection-description"])
        self.l_default_printer_paper_width_description.setText(session.get("msg")["settings"]["default-printer-paper-width-description"])
        self.le_default_printer_paper_width.setPlaceholderText(session.get("msg")["settings"]["default-printer-paper-width-placeholder"])
        self.c_default_printer_autocut.setText(session.get("msg")["settings"]["default-printer-autocut-description"])
        self.l_default_orders_printer_title.setText(session.get("msg")["settings"]["default-printer-for-orders-title"])
        self.l_default_orders_printer_selection_description.setText(session.get("msg")["settings"]["default-printer-for-orders-selection-description"])
        self.le_default_orders_printer_paper_width.setPlaceholderText(session.get("msg")["settings"]["default-printer-paper-width-placeholder"])
        self.c_default_orders_printer_autocut.setText(session.get("msg")["settings"]["default-printer-autocut-description"])
        self.l_confirm_restart_warning.setText(session.get("msg")["settings"]["confirm-restart-warning"])
        self.b_confirm.setText(session.get("msg")["main_messages"]["confirm"])

    # Press confirm button
    def confirm(self):
        # Get fields
        style = self.cb_styles.currentText().lower()
        language = self.cb_language.currentText().lower()
        header = self.te_header.toPlainText()
        db_connection = self.le_db_connection.text().replace(" ", "")
        default_printer = next((k for k, v in self.printers_dict.items() if v == self.cb_printers_list.currentText()), "")
        default_printer_paper_width = self.le_default_printer_paper_width.text()
        default_printer_autocut = self.c_default_printer_autocut.isChecked()
        default_orders_printer = next((k for k, v in self.printers_dict.items() if v == self.cb_orders_printers_list.currentText()), "")
        default_orders_printer_paper_width = self.le_default_orders_printer_paper_width.text()
        default_orders_printer_autocut = self.c_default_orders_printer_autocut.isChecked()

        numeric_default_printer_paper_width = 0
        numeric_default_orders_printer_paper_width = 0

        if default_printer_paper_width != "":
            try:
                numeric_default_printer_paper_width = int(default_printer_paper_width)
                if numeric_default_printer_paper_width < 1:
                    error_msg = QMessageBox(self)
                    error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
                    error_msg.setText(session.get("msg")["errors"]["printer-paper-width"])
                    return error_msg.exec()
            except:
                error_msg = QMessageBox(self)
                error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
                error_msg.setText(session.get("msg")["errors"]["printer-paper-width"])
                return error_msg.exec()

        if default_orders_printer_paper_width != "":
            try:
                numeric_default_orders_printer_paper_width = int(default_orders_printer_paper_width)
                if numeric_default_orders_printer_paper_width < 1:
                    error_msg = QMessageBox(self)
                    error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
                    error_msg.setText(session.get("msg")["errors"]["printer-paper-width"])
                    return error_msg.exec()
            except:
                error_msg = QMessageBox(self)
                error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
                error_msg.setText(session.get("msg")["errors"]["printer-paper-width"])
                return error_msg.exec()

        self._pending_settings = (
            style,
            language,
            header,
            db_connection,
            default_printer,
            numeric_default_printer_paper_width,
            default_printer_autocut,
            default_orders_printer,
            numeric_default_orders_printer_paper_width,
            default_orders_printer_autocut,
        )

        # If no DB connection string is provided, save directly
        if db_connection == "":
            self._finalize_save_and_restart()
            return

        # Disable confirm button during async check
        self.b_confirm.setEnabled(False)

        # Show non-blocking loading dialog
        self.connection_test_msg = QMessageBox(self)
        self.connection_test_msg.setWindowTitle(session.get("msg")["settings"]["database-connection-title"])
        self.connection_test_msg.setText(session.get("msg")["settings"]["database-connection-test"])
        self.connection_test_msg.setStandardButtons(QMessageBox.StandardButton.NoButton)
        self.connection_test_msg.setWindowFlags(
            self.connection_test_msg.windowFlags() | Qt.WindowType.WindowStaysOnTopHint
        )
        self.connection_test_msg.show()

        # Start registered db_ping thread
        threads_manager.start_thread(
            "db_ping",
            db_connection,
            timeout=3000,
            on_success=self._on_db_test_success,
            on_error=self._on_db_test_error,
            replace_if_running=True,
        )

    def _close_connection_test_msg(self):
        msg = getattr(self, "connection_test_msg", None)
        if msg is not None:
            msg.hide()
            msg.close()
            msg.deleteLater()
            self.connection_test_msg = None

    def _on_db_test_success(self, _result):
        self._close_connection_test_msg()
        QApplication.processEvents()
        self._finalize_save_and_restart()

    def _on_db_test_error(self, _exc: Exception):
        self._close_connection_test_msg()
        QApplication.processEvents()
        self.b_confirm.setEnabled(True)

        error_msg = QMessageBox(self)
        error_msg.setWindowTitle(session.get("msg")["errors"]["error"])
        error_msg.setText(session.get("msg")["errors"]["db-connection-failed"])
        error_msg.exec()

    def _finalize_save_and_restart(self):
        self.b_confirm.setEnabled(False)

        (
            style,
            language,
            header,
            db_connection,
            default_printer,
            numeric_default_printer_paper_width,
            default_printer_autocut,
            default_orders_printer,
            numeric_default_orders_printer_paper_width,
            default_orders_printer_autocut,
        ) = self._pending_settings

        # Write settings to local database
        write_settings(
            style,
            language,
            header,
            db_connection,
            default_printer,
            numeric_default_printer_paper_width,
            default_printer_autocut,
            default_orders_printer,
            numeric_default_orders_printer_paper_width,
            default_orders_printer_autocut,
        )

        # Restart application
        self._restart_application()

    def _restart_application(self) -> None:
        # Flag application to close programmatically
        app_instance = QApplication.instance()
        if app_instance is not None:
            app_instance.setProperty("is_restarting", True)

        program = sys.executable
        args = sys.argv[1:] if len(sys.argv) > 1 else [sys.argv[0]]
        workdir = str(Path(sys.argv[0]).resolve().parent)

        # Close all windows
        if app_instance is not None:
            windows_manager.close_all_windows()

        def _launch_and_quit() -> None:
            QProcess.startDetached(program, args, workdir)
            QCoreApplication.quit()

        QTimer.singleShot(150, _launch_and_quit)
