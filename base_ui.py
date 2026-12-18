"""base_ui.py - the common dashboard layout used by Customer, Driver and Admin.

Header (brand + user + logout) / sidebar navigation / content area.
Each role subclasses Dashboard and defines NAV plus one `page_*` method per page.
"""
import tkinter as tk
from tkinter import messagebox

from theme import (APP_NAME, SLOGAN, YELLOW, YELLOW_DARK, DARK, DARK_2, BG, MUTED, RED,
                   font, HoverButton)


class Dashboard(tk.Frame):
    # [OOP - Class & Inheritance] Dashboard inherits from tk.Frame, acting as a reusable
# base frame with shared layout and page-switching behavior for role subclasses.
    NAV = []  # [(label, method_name), ...]

    def __init__(self, parent, app, user):
        super().__init__(parent, bg=BG)
        self.app, self.db, self.user = app, app.db, user
        self.nav_buttons = {}
        self._build_header()
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True)
        self._build_sidebar(body)
        self.content = tk.Frame(body, bg=BG)
        self.content.pack(side="right", fill="both", expand=True, padx=26, pady=20)
        self.show_page(self.NAV[0][1])

    # ------------------------------------------------------------- layout
    def _build_header(self):
        bar = tk.Frame(self, bg=DARK, height=64)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text="TAXI", font=font(12, "bold"), bg=YELLOW, fg=DARK,
                 padx=10, pady=4).pack(side="left", padx=(20, 10))
        title = tk.Frame(bar, bg=DARK)
        title.pack(side="left")
        tk.Label(title, text=APP_NAME, font=font(13, "bold"), fg="white", bg=DARK).pack(anchor="w")
        tk.Label(title, text=SLOGAN, font=(font(9)[0], 9, "italic"), fg=YELLOW, bg=DARK).pack(anchor="w")

        HoverButton(bar, "Logout", self.logout, bg=RED, fg="white", hover="#C93A3F",
                    size=10, pady=5).pack(side="right", padx=20)
        who = tk.Frame(bar, bg=DARK)
        who.pack(side="right", padx=8)
        tk.Label(who, text=self.user["full_name"], font=font(11, "bold"), fg="white",
                 bg=DARK).pack(anchor="e")
        tk.Label(who, text=self.user["role"].upper(), font=font(8, "bold"), fg=YELLOW,
                 bg=DARK).pack(anchor="e")

    def _build_sidebar(self, parent):
        side = tk.Frame(parent, bg=DARK_2, width=220)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="MENU", font=font(9, "bold"), fg=MUTED, bg=DARK_2).pack(
            anchor="w", padx=22, pady=(22, 8))
        for label, method in self.NAV:
            btn = tk.Button(side, text=label, anchor="w", font=font(11, "bold"), fg="white",
                            bg=DARK_2, activebackground=DARK, activeforeground=YELLOW, relief="flat",
                            bd=0, cursor="hand2", padx=22, pady=12,
                            command=lambda m=method: self.show_page(m))
            btn.pack(fill="x")
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg=DARK) if b["bg"] != YELLOW else None)
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg=DARK_2) if b["bg"] != YELLOW else None)
            self.nav_buttons[method] = btn

    # ------------------------------------------------------------ paging
    def show_page(self, method):
        for child in self.content.winfo_children():
            child.destroy()
        for name, btn in self.nav_buttons.items():
            active = name == method
            btn.config(bg=YELLOW if active else DARK_2, fg=DARK if active else "white")
        getattr(self, method)(self.content)

    def page_title(self, parent, title, subtitle=""):
        box = tk.Frame(parent, bg=BG)
        box.pack(fill="x", pady=(0, 14))
        tk.Label(box, text=title, font=font(20, "bold"), fg=DARK, bg=BG).pack(anchor="w")
        if subtitle:
            tk.Label(box, text=subtitle, font=font(10), fg=MUTED, bg=BG).pack(anchor="w")

    def logout(self):
        if messagebox.askyesno("Logout", "Are you sure you want to log out?"):
            self.app.show_login()
