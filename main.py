"""main.py - entry point of the Taxi Booking System.
"""
import sys
import tkinter as tk
from tkinter import messagebox

from admin_ui import AdminDashboard
from auth_ui import LoginFrame, RegisterFrame
from customer_ui import CustomerDashboard
from database import Database
from driver_ui import DriverDashboard
from theme import APP_NAME, SLOGAN, apply_styles
# [OOP - First-Class Classes in a Dict] Maps role strings to dashboard *classes* (not instances)
# so the right class can be instantiated dynamically at runtime based on user["role"].
DASHBOARDS = {"Customer": CustomerDashboard, "Driver": DriverDashboard, "Admin": AdminDashboard}


class App(tk.Tk):
    """Main window - swaps between login, register and the colorole dashboards."""
# [Method - Constructor] Runs automatically when `App()` is instantiated.
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME}  -  {SLOGAN}")
        width, height = 1200, 740
        x = (self.winfo_screenwidth() - width) // 2
        y = max((self.winfo_screenheight() - height) // 2 - 20, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(1100, 680)
        apply_styles(self)

        self.db = Database()
        self.current = None
        try:
            self.db.connect()
        except Exception as err:  # connection problems must not crash the app
            messagebox.showerror(
                "Database connection failed",
                "Could not connect to MySQL.\n\nCheck that the server is running and that the host, "
                "port, user and password in database.py are correct.\n\nDetails: " + str(err))
            self.destroy()
            sys.exit(1)
        self.show_login()

    def _switch(self, frame):
        if self.current is not None:
            self.current.destroy()
        self.current = frame
        frame.pack(fill="both", expand=True)

    def show_login(self):
        self._switch(LoginFrame(self, self))

    def show_register(self):
        self._switch(RegisterFrame(self, self))

    def show_dashboard(self, user):
        self._switch(DASHBOARDS[user["role"]](self, self, user))


if __name__ == "__main__":
    try:  # sharper text on high-DPI Windows screens
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    App().mainloop()