"""auth_ui.py - Login and Registration screens (split layout with taxi artwork)."""
import tkinter as tk
from tkinter import messagebox, ttk

from theme import (APP_NAME, SLOGAN, YELLOW, YELLOW_DARK, DARK, DARK_2, WHITE, TEXT, MUTED,
                   BLUE, font, HoverButton, FormField, draw_taxi)
from utils import TAXI_TYPES, validate_registration, db_guard


class AuthBase(tk.Frame):
    """Left: dark brand panel with the taxi. Right: white form area."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=WHITE)
        self.app = app
        left = tk.Frame(self, bg=DARK, width=430)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        self._build_brand(left)
        self.right = tk.Frame(self, bg=WHITE)
        self.right.pack(side="right", fill="both", expand=True)

    def _build_brand(self, left):
        box = tk.Frame(left, bg=DARK)
        box.place(relx=0.5, rely=0.5, anchor="center")
        canvas = tk.Canvas(box, width=430, height=230, bg=DARK, highlightthickness=0)
        canvas.pack()
        # city skyline
        for i, h in enumerate((70, 110, 85, 130, 95, 120, 75, 105)):
            x = 20 + i * 50
            canvas.create_rectangle(x, 175 - h, x + 38, 175, fill=DARK_2, outline="")
        canvas.create_line(0, 177, 430, 177, fill="#3A4157", width=2)
        draw_taxi(canvas, 225, 135, 1.0)
        canvas.create_line(0, 200, 430, 200, fill="#3A4157", width=3, dash=(18, 14))

        tk.Label(box, text=APP_NAME.upper(), font=font(20, "bold"), fg="white", bg=DARK).pack(pady=(14, 2))
        tk.Label(box, text=SLOGAN, font=(font(16)[0], 17, "italic bold"), fg=YELLOW, bg=DARK).pack()
        tk.Label(box, text="Book a ride in seconds.\nSafe, fast and affordable taxis at your fingertips.",
                 font=font(10), fg="#A7AEC3", bg=DARK, justify="center").pack(pady=(14, 0))
        tk.Label(left, text="L4 Software Engineering  |  Final Project", font=font(8), fg="#6E768D",
                 bg=DARK).pack(side="bottom", pady=14)

    def _center_form(self, width=400):
        form = tk.Frame(self.right, bg=WHITE, width=width)
        form.place(relx=0.5, rely=0.5, anchor="center")
        return form


# ===========================================================================
class LoginFrame(AuthBase):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = self._center_form()
        tk.Label(form, text="Welcome Back", font=font(26, "bold"), fg=DARK, bg=WHITE).pack(anchor="w")
        tk.Label(form, text="Login to continue your journey", font=font(11), fg=MUTED,
                 bg=WHITE).pack(anchor="w", pady=(0, 18))

        # role selector
        tk.Label(form, text="LOGIN AS", font=font(9, "bold"), fg=MUTED, bg=WHITE).pack(anchor="w")
        self.role = tk.StringVar(value="Customer")
        roles = tk.Frame(form, bg=WHITE)
        roles.pack(fill="x", pady=(4, 14))
        for r in ("Customer", "Driver", "Admin"):
            tk.Radiobutton(roles, text=r, value=r, variable=self.role, indicatoron=False,
                           font=font(10, "bold"), bg="#EEF0F5", fg=TEXT, selectcolor=YELLOW,
                           activebackground=YELLOW_DARK, relief="flat", bd=0, cursor="hand2",
                           padx=18, pady=8).pack(side="left", expand=True, fill="x", padx=2)

        self.email = FormField(form, "EMAIL ADDRESS", width=38)
        self.email.pack(fill="x", pady=(0, 10))
        self.password = FormField(form, "PASSWORD", show="*", width=38)
        self.password.pack(fill="x")

        self.show_pw = tk.BooleanVar(value=False)
        tk.Checkbutton(form, text="Show password", variable=self.show_pw, command=self._toggle_pw,
                       font=font(9), bg=WHITE, fg=MUTED, activebackground=WHITE, cursor="hand2",
                       selectcolor=WHITE).pack(anchor="w", pady=(6, 14))

        HoverButton(form, "LOGIN", self.do_login, size=12, pady=10).pack(fill="x")

        link = tk.Frame(form, bg=WHITE)
        link.pack(pady=(18, 0))
        tk.Label(link, text="New to Taxi Booking?", font=font(10), fg=MUTED, bg=WHITE).pack(side="left")
        reg = tk.Label(link, text=" Create an account", font=font(10, "bold"), fg=BLUE, bg=WHITE,
                       cursor="hand2")
        reg.pack(side="left")
        reg.bind("<Button-1>", lambda e: app.show_register())
        tk.Label(form, text="Admin accounts are created by the system and cannot be registered.",
                 font=font(8), fg=MUTED, bg=WHITE).pack(pady=(8, 0))

        self.email.entry.focus_set()
        for field in (self.email, self.password):
            field.entry.bind("<Return>", lambda e: self.do_login())

    def _toggle_pw(self):
        self.password.entry.config(show="" if self.show_pw.get() else "*")

    @db_guard
    def do_login(self):
        email, pw = self.email.get(), self.password.get(strip=False)
        if not email or not pw:
            messagebox.showwarning("Missing details", "Please enter both email and password.")
            return
        user = self.app.db.login(email, pw, self.role.get())
        if user is None:
            messagebox.showerror("Login failed",
                                 "Invalid email, password or role.\nPlease check your details and try again.")
            self.password.clear()
            return
        self.app.show_dashboard(user)


# ===========================================================================
class RegisterFrame(AuthBase):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = self._center_form()
        tk.Label(form, text="Create Account", font=font(24, "bold"), fg=DARK, bg=WHITE).pack(anchor="w")
        tk.Label(form, text="Join us and ride with confidence", font=font(11), fg=MUTED,
                 bg=WHITE).pack(anchor="w", pady=(0, 12))

        tk.Label(form, text="REGISTER AS", font=font(9, "bold"), fg=MUTED, bg=WHITE).pack(anchor="w")
        self.role = tk.StringVar(value="Customer")
        roles = tk.Frame(form, bg=WHITE)
        roles.pack(fill="x", pady=(4, 12))
        for r in ("Customer", "Driver"):
            tk.Radiobutton(roles, text=r, value=r, variable=self.role, indicatoron=False,
                           font=font(10, "bold"), bg="#EEF0F5", fg=TEXT, selectcolor=YELLOW,
                           activebackground=YELLOW_DARK, relief="flat", bd=0, cursor="hand2",
                           padx=18, pady=7, command=self._toggle_driver_fields).pack(
                side="left", expand=True, fill="x", padx=2)

        grid = tk.Frame(form, bg=WHITE)
        grid.pack()
        self.fields = {}

        def add(key, label, show, row, col, span=1):
            field = FormField(grid, label, show=show, width=21)
            field.grid(row=row, column=col, columnspan=span, sticky="ew", padx=6, pady=4)
            self.fields[key] = field

        add("full_name", "FULL NAME", "", 0, 0)
        add("phone", "PHONE (10 digits)", "", 0, 1)
        add("email", "EMAIL ADDRESS", "", 1, 0, 2)
        add("password", "PASSWORD", "*", 2, 0)
        add("confirm", "CONFIRM PASSWORD", "*", 2, 1)

        # driver-only fields
        self.driver_holder = tk.Frame(form, bg=WHITE)
        self.driver_holder.pack()
        self.driver_box = tk.Frame(self.driver_holder, bg=WHITE)
        dgrid = tk.Frame(self.driver_box, bg=WHITE)
        dgrid.pack()
        self.fields["license_number"] = FormField(dgrid, "LICENSE NUMBER", width=21)
        self.fields["vehicle_number"] = FormField(dgrid, "VEHICLE NUMBER", width=21)
        self.fields["model"] = FormField(dgrid, "VEHICLE MODEL", width=21)
        self.fields["license_number"].grid(row=0, column=0, padx=6, pady=4)
        self.fields["vehicle_number"].grid(row=0, column=1, padx=6, pady=4)
        self.fields["model"].grid(row=1, column=0, padx=6, pady=4)
        type_box = tk.Frame(dgrid, bg=WHITE)
        type_box.grid(row=1, column=1, padx=6, pady=4, sticky="ew")
        tk.Label(type_box, text="TAXI TYPE", font=font(9, "bold"), fg=MUTED, bg=WHITE,
                 anchor="w").pack(fill="x")
        self.taxi_type = ttk.Combobox(type_box, values=TAXI_TYPES, state="readonly", width=19,
                                      font=font(11))
        self.taxi_type.set(TAXI_TYPES[0])
        self.taxi_type.pack(fill="x", pady=(3, 0), ipady=4)

        self.show_pw = tk.BooleanVar(value=False)
        tk.Checkbutton(form, text="Show passwords", variable=self.show_pw, command=self._toggle_pw,
                       font=font(9), bg=WHITE, fg=MUTED, activebackground=WHITE, cursor="hand2",
                       selectcolor=WHITE).pack(anchor="w", padx=6, pady=(4, 6))

        HoverButton(form, "CREATE ACCOUNT", self.do_register, size=12, pady=10).pack(fill="x", padx=6)
        back = tk.Label(form, text="Already have an account?  Login", font=font(10, "bold"), fg=BLUE,
                        bg=WHITE, cursor="hand2")
        back.pack(pady=(12, 0))
        back.bind("<Button-1>", lambda e: app.show_login())

    def _toggle_driver_fields(self):
        if self.role.get() == "Driver":
            self.driver_box.pack()
        else:
            self.driver_box.pack_forget()

    def _toggle_pw(self):
        show = "" if self.show_pw.get() else "*"
        for key in ("password", "confirm"):
            self.fields[key].entry.config(show=show)

    @db_guard
    def do_register(self):
        role = self.role.get()
        data = {k: f.get(strip=(k not in ("password", "confirm"))) for k, f in self.fields.items()}
        data["taxi_type"] = self.taxi_type.get()
        error = validate_registration(data, role)
        if error:
            messagebox.showwarning("Check your details", error)
            return
        ok, message = self.app.db.register_user(
            data["full_name"], data["email"], data["phone"], data["password"], role,
            data["license_number"], data["vehicle_number"], data["model"], data["taxi_type"])
        if not ok:
            messagebox.showerror("Registration failed", message)
            return
        messagebox.showinfo("Welcome aboard!", f"{message}\nYou can now log in as a {role}.")
        self.app.show_login()
