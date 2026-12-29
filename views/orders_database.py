# **********************************************
# ---------------- 98 SOFTWARES ----------------
# ------------ ORDERS DATABASE VIEW ------------
# **********************************************

# Session import
from modules.session import session

# Base window import
from views.base_window import BaseWindow

# ** Main Window **
class OrdersDatabaseWindow(BaseWindow):
    def __init__(self):
        super().__init__(title=session.get("msg")["orders_database_view"]["title"])
