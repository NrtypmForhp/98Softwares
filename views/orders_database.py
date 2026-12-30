# **********************************************
# ---------------- 98 SOFTWARES ----------------
# ------------ ORDERS DATABASE VIEW ------------
# **********************************************

from PySide6.QtWidgets import QCalendarWidget, QPushButton, QHBoxLayout, QFrame, QVBoxLayout
from PySide6.QtCore import Qt

# Session import
from modules.session import session

# Base window import
from views.base_window import BaseWindow

# Components import
from views.components import RangeCalendarWidget, TimeRangeWidget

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

        time_and_buttons_lay = QVBoxLayout()
        time_and_buttons_lay.setSpacing(5)

        self.tr_time_selector = TimeRangeWidget()
        time_and_buttons_lay.addWidget(self.tr_time_selector, alignment=Qt.AlignmentFlag.AlignCenter)

        b_query = QPushButton(session.get("msg")["main_messages"]["query"])
        b_query.setAccessibleName("b_main")
        b_query.clicked.connect(self.check_date_and_time)
        time_and_buttons_lay.addWidget(b_query, alignment=Qt.AlignmentFlag.AlignCenter)

        time_and_buttons_lay.addStretch()

        f_top_frame_lay.addLayout(time_and_buttons_lay, stretch=5)

        # ** Bottom frame **
        f_bottom_frame = QFrame()
        self.lay.addWidget(f_bottom_frame, stretch=7)

    def check_date_and_time(self) -> None:
        print(self.c_dates_calendar.get_date_range())
        print(self.tr_time_selector.get_time())
