"""customer_ui.py - Customer dashboard: search/select/book taxi, cancel, pay, rate driver."""
import tkinter as tk
from tkinter import messagebox, ttk

from base_ui import Dashboard
from theme import (YELLOW, DARK, BG, WHITE, TEXT, MUTED, BORDER, GREEN, BLUE, PURPLE, RED,
                   font, HoverButton, Card, Dialog, stat_row, make_table, clear_table)
from utils import LOCATIONS, estimate_fare, rs, db_guard

PAYMENT_METHODS = ["Cash", "eSewa", "Khalti", "Card"]


class CustomerDashboard(Dashboard):
    NAV = [("Home", "page_home"), ("Book a Taxi", "page_book"), ("My Bookings", "page_bookings")]

    # ------------------------------------------------------------------ Home
    @db_guard
    def page_home(self, parent):
        first = self.user["full_name"].split()[0]
        self.page_title(parent, f"Hello, {first}!", "Where would you like to go today?")
        s = self.db.customer_stats(self.user["user_id"])
        stat_row(parent, [("Total Bookings", int(s["total"]), BLUE),
                          ("Active Bookings", int(s["active"]), YELLOW),
                          ("Completed Trips", int(s["completed"]), GREEN),
                          ("Total Spent", rs(s["spent"]), PURPLE)])

        card = Card(parent)
        card.pack(fill="x")
        inner = tk.Frame(card, bg=WHITE)
        inner.pack(fill="x", padx=24, pady=20)
        tk.Label(inner, text="How it works", font=font(14, "bold"), fg=DARK, bg=WHITE).pack(anchor="w")
        steps = tk.Frame(inner, bg=WHITE)
        steps.pack(fill="x", pady=(14, 8))
        for i, (title, text) in enumerate([
                ("Search", "Enter your pickup and drop location."),
                ("Select & Book", "Pick the taxi that suits you."),
                ("Pay & Rate", "Pay after the driver confirms, then rate the ride.")], 1):
            steps.columnconfigure(i - 1, weight=1, uniform="step")
            box = tk.Frame(steps, bg=WHITE)
            box.grid(row=0, column=i - 1, sticky="nw", padx=(0, 16))
            tk.Label(box, text=str(i), font=font(14, "bold"), bg=YELLOW, fg=DARK, width=3,
                     pady=3).pack(anchor="w")
            tk.Label(box, text=title, font=font(12, "bold"), fg=DARK, bg=WHITE).pack(anchor="w", pady=(8, 0))
            tk.Label(box, text=text, font=font(10), fg=MUTED, bg=WHITE, wraplength=220,
                     justify="left").pack(anchor="w")
        HoverButton(inner, "Book a Taxi Now", lambda: self.show_page("page_book"),
                    size=12, pady=10).pack(anchor="w", pady=(14, 0))

    # ------------------------------------------------------------ Book a taxi
    def page_book(self, parent):
        self.page_title(parent, "Book a Taxi", "Search available taxis, select one and confirm your booking.")
        card = Card(parent)
        card.pack(fill="x")
        row = tk.Frame(card, bg=WHITE)
        row.pack(fill="x", padx=20, pady=16)
        places = sorted(LOCATIONS)
        self.pickup = self._combo(row, "PICKUP LOCATION", places, 0)
        self.drop = self._combo(row, "DROP LOCATION", places, 1)
        HoverButton(row, "Search Taxi", self.search_taxi, size=11, pady=9).grid(
            row=0, column=2, sticky="s", padx=(10, 0))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)
        tk.Label(card, text="Choose from the list or type an exact address. Fares are estimated "
                            "from distance and taxi type.", font=font(9), fg=MUTED, bg=WHITE
                 ).pack(anchor="w", padx=20, pady=(0, 12))

        self.summary = tk.Label(parent, text="", font=font(10, "bold"), fg=DARK, bg=BG, anchor="w")
        self.summary.pack(fill="x", pady=(14, 6))
        frame, self.taxi_tree = make_table(parent, [
            ("Taxi ID", 70, "center"), ("Vehicle No.", 130, "w"), ("Model", 140, "w"),
            ("Type", 100, "center"), ("Driver", 170, "w"), ("Phone", 110, "center"),
            ("Rating", 80, "center"), ("Est. Fare", 110, "e")], height=9)
        frame.pack(fill="both", expand=True)
        HoverButton(parent, "Book Selected Taxi", self.book_taxi, size=12, pady=10).pack(
            anchor="e", pady=(12, 0))
        self.taxi_data = {}

    def _combo(self, parent, label, values, col):
        box = tk.Frame(parent, bg=WHITE)
        box.grid(row=0, column=col, sticky="ew", padx=(0, 10))
        tk.Label(box, text=label, font=font(9, "bold"), fg=MUTED, bg=WHITE, anchor="w").pack(fill="x")
        combo = ttk.Combobox(box, values=values, font=font(11))
        combo.pack(fill="x", pady=(3, 0), ipady=4)
        return combo

    @db_guard
    def search_taxi(self):
        pickup, drop = self.pickup.get().strip(), self.drop.get().strip()
        if not pickup or not drop:
            messagebox.showwarning("Missing location", "Please enter both pickup and drop locations.")
            return
        if pickup.lower() == drop.lower():
            messagebox.showwarning("Invalid trip", "Pickup and drop locations must be different.")
            return
        taxis = self.db.list_available_taxis()
        clear_table(self.taxi_tree)
        self.taxi_data = {}
        if not taxis:
            self.summary.config(text="")
            messagebox.showinfo("No taxis", "No taxis are available right now. Please try again shortly.")
            return
        km = None
        for t in taxis:
            fare, km, exact = estimate_fare(t["taxi_type"], pickup, drop)
            rating = f"{t['rating']:.1f} \u2605" if float(t["rating"]) else "New"
            self.taxi_tree.insert("", "end", iid=str(t["taxi_id"]),
                                  values=(t["taxi_id"], t["vehicle_number"], t["model"], t["taxi_type"],
                                          t["driver_name"], t["phone"], rating, rs(fare)))
            self.taxi_data[str(t["taxi_id"])] = (t, fare)
        note = "" if exact else " (default estimate - exact address not in our map)"
        self.summary.config(text=f"{len(taxis)} taxi(s) available  |  {pickup} \u2192 {drop}  |  "
                                 f"~{km} km{note}")

    @db_guard
    def book_taxi(self):
        sel = self.taxi_tree.selection()
        if not sel:
            messagebox.showwarning("Select a taxi", "Please select a taxi before booking.")
            return
        taxi, fare = self.taxi_data[sel[0]]
        pickup, drop = self.pickup.get().strip(), self.drop.get().strip()
        if not messagebox.askyesno(
                "Confirm booking",
                f"Book this taxi?\n\nRoute: {pickup} \u2192 {drop}\nTaxi: {taxi['vehicle_number']} "
                f"({taxi['model']}, {taxi['taxi_type']})\nDriver: {taxi['driver_name']}\n"
                f"Estimated fare: {rs(fare)}"):
            return
        booking_id = self.db.create_booking(self.user["user_id"], taxi["taxi_id"], taxi["driver_id"],
                                            pickup, drop, fare)
        messagebox.showinfo("Booking placed", f"Your booking #{booking_id} has been sent to the driver.\n"
                                              "You can pay once the driver confirms it.")
        self.show_page("page_bookings")

    # ------------------------------------------------------------ My bookings
    def page_bookings(self, parent):
        self.page_title(parent, "My Bookings", "Track, cancel, pay for and rate your trips.")
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        HoverButton(bar, "Make Payment", self.pay_booking, bg=GREEN, fg="white", hover="#25995F").pack(side="left")
        HoverButton(bar, "Rate Driver", self.rate_booking, bg=BLUE, fg="white", hover="#2F6FD1").pack(
            side="left", padx=8)
        HoverButton(bar, "Cancel Booking", self.cancel_booking, bg=RED, fg="white", hover="#C93A3F").pack(side="left")
        HoverButton(bar, "Refresh", self.load_bookings, bg=DARK, fg="white", hover="#363D52").pack(side="right")
        frame, self.book_tree = make_table(parent, [
            ("ID", 50, "center"), ("Pickup", 150, "w"), ("Drop", 150, "w"), ("Date", 140, "center"),
            ("Fare", 100, "e"), ("Driver", 150, "w"), ("Vehicle", 110, "center"), ("Status", 100, "center")],
            height=14)
        frame.pack(fill="both", expand=True)
        self.load_bookings()

    @db_guard
    def load_bookings(self):
        clear_table(self.book_tree)
        self.booking_rows = {}
        for b in self.db.customer_bookings(self.user["user_id"]):
            self.booking_rows[str(b["booking_id"])] = b
            self.book_tree.insert("", "end", iid=str(b["booking_id"]), tags=(b["booking_status"],), values=(
                b["booking_id"], b["pickup_location"], b["drop_location"],
                b["booking_date"].strftime("%d %b %Y %H:%M"), rs(b["fare"]), b["driver_name"],
                b["vehicle_number"], b["booking_status"]))

    def _selected_booking(self):
        sel = self.book_tree.selection()
        if not sel:
            messagebox.showwarning("No booking selected", "Please select a booking from the table first.")
            return None
        return self.booking_rows[sel[0]]

    @db_guard
    def cancel_booking(self):
        b = self._selected_booking()
        if not b:
            return
        if b["booking_status"] not in ("Pending", "Confirmed"):
            messagebox.showwarning("Cannot cancel", f"A {b['booking_status'].lower()} booking cannot be cancelled.")
            return
        if messagebox.askyesno("Cancel booking", f"Are you sure you want to cancel booking #{b['booking_id']}?"):
            self.db.update_booking_status(b["booking_id"], "Cancelled")
            messagebox.showinfo("Cancelled", "Your booking has been cancelled.")
            self.load_bookings()

    def pay_booking(self):
        b = self._selected_booking()
        if not b:
            return
        if b["booking_status"] == "Completed":
            messagebox.showinfo("Already paid", "This booking has already been paid.")
        elif b["booking_status"] != "Confirmed":
            messagebox.showwarning("Payment not available",
                                   "You can pay only after the driver has confirmed your booking.")
        else:
            PaymentDialog(self, b)

    def rate_booking(self):
        b = self._selected_booking()
        if not b:
            return
        if b["booking_status"] != "Completed":
            messagebox.showwarning("Cannot rate yet", "You can rate the driver after the trip is paid.")
        elif b["rated"]:
            messagebox.showinfo("Already rated", "You have already rated this trip. Thank you!")
        else:
            RatingDialog(self, b)


class PaymentDialog(Dialog):
    def __init__(self, dashboard, booking):
        super().__init__(dashboard, "Make Payment", 400, 360)
        self.dash, self.booking = dashboard, booking
        b = self.body
        tk.Label(b, text=f"Booking #{booking['booking_id']}", font=font(11, "bold"), fg=DARK, bg=WHITE).pack(anchor="w")
        tk.Label(b, text=f"{booking['pickup_location']} \u2192 {booking['drop_location']}", font=font(10),
                 fg=MUTED, bg=WHITE).pack(anchor="w")
        tk.Label(b, text=rs(booking["fare"]), font=font(28, "bold"), fg=GREEN, bg=WHITE).pack(pady=14)
        tk.Label(b, text="PAYMENT METHOD", font=font(9, "bold"), fg=MUTED, bg=WHITE).pack(anchor="w")
        self.method = ttk.Combobox(b, values=PAYMENT_METHODS, state="readonly", font=font(11))
        self.method.set(PAYMENT_METHODS[0])
        self.method.pack(fill="x", pady=(3, 16), ipady=4)
        HoverButton(b, "Pay Now", self.pay, bg=GREEN, fg="white", hover="#25995F", size=12, pady=9).pack(fill="x")

    @db_guard
    def pay(self):
        self.dash.db.make_payment(self.booking["booking_id"], self.booking["fare"], self.method.get())
        messagebox.showinfo("Payment successful",
                            f"Paid {rs(self.booking['fare'])} via {self.method.get()}.\n"
                            "Thank you! Please rate your driver.", parent=self)
        self.destroy()
        self.dash.load_bookings()


class RatingDialog(Dialog):
    def __init__(self, dashboard, booking):
        super().__init__(dashboard, "Rate Your Driver", 400, 400)
        self.dash, self.booking, self.value = dashboard, booking, 0
        b = self.body
        tk.Label(b, text=f"How was your ride with {booking['driver_name']}?", font=font(11, "bold"),
                 fg=DARK, bg=WHITE, wraplength=340).pack()
        stars = tk.Frame(b, bg=WHITE)
        stars.pack(pady=10)
        self.star_lbls = []
        for i in range(1, 6):
            lbl = tk.Label(stars, text="\u2605", font=font(30), fg=BORDER, bg=WHITE, cursor="hand2")
            lbl.pack(side="left", padx=3)
            lbl.bind("<Button-1>", lambda e, v=i: self.set_value(v))
            self.star_lbls.append(lbl)
        tk.Label(b, text="REVIEW (optional)", font=font(9, "bold"), fg=MUTED, bg=WHITE).pack(anchor="w")
        self.comment = tk.Text(b, height=4, font=font(10), relief="flat", bg="#F7F8FB", fg=TEXT,
                               highlightthickness=1, highlightbackground=BORDER, highlightcolor=YELLOW)
        self.comment.pack(fill="x", pady=(3, 14))
        HoverButton(b, "Submit Rating", self.submit, size=12, pady=9).pack(fill="x")

    def set_value(self, v):
        self.value = v
        for i, lbl in enumerate(self.star_lbls, 1):
            lbl.config(fg=YELLOW if i <= v else BORDER)

    @db_guard
    def submit(self):
        if self.value == 0:
            messagebox.showwarning("Select stars", "Please choose a star rating (1-5).", parent=self)
            return
        comment = self.comment.get("1.0", "end").strip()[:250]
        self.dash.db.add_rating(self.booking["booking_id"], self.value, comment)
        messagebox.showinfo("Thank you!", "Your rating has been submitted.", parent=self)
        self.destroy()
        self.dash.load_bookings()