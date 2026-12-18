"""driver_ui.py - Driver dashboard: availability, view bookings, accept / reject / confirm."""
import tkinter as tk
from tkinter import messagebox

from base_ui import Dashboard
from theme import (YELLOW, DARK, BG, WHITE, MUTED, GREEN, BLUE, PURPLE, RED,
                   font, HoverButton, Card, stat_row, make_table, clear_table)
from utils import rs, db_guard


class DriverDashboard(Dashboard):
    NAV = [("Home", "page_home"), ("Booking Requests", "page_bookings")]

    # ------------------------------------------------------------------ Home
    @db_guard
    def page_home(self, parent):
        self.page_title(parent, "Driver Home", "Stay online to receive booking requests.")
        did = self.user["driver_id"]
        s = self.db.driver_stats(did)
        stat_row(parent, [("Pending Requests", int(s["pending"]), YELLOW),
                          ("Confirmed Trips", int(s["confirmed"]), BLUE),
                          ("Completed Trips", int(s["completed"]), GREEN),
                          ("Earnings", rs(s["earnings"]), PURPLE),
                          ("Average Rating", f"{s['rating']:.1f} \u2605" if s["rating"] else "No ratings", DARK)])

        profile = self.db.get_driver_profile(did)
        card = Card(parent)
        card.pack(fill="x")
        inner = tk.Frame(card, bg=WHITE)
        inner.pack(fill="x", padx=24, pady=20)
        top = tk.Frame(inner, bg=WHITE)
        top.pack(fill="x")
        tk.Label(top, text="My Profile & Taxi", font=font(14, "bold"), fg=DARK, bg=WHITE).pack(side="left")
        self.avail_btn = HoverButton(top, "", self.toggle_availability, size=10, pady=6)
        self.avail_btn.pack(side="right")
        self.available = bool(profile["availability"])
        self._paint_availability()

        grid = tk.Frame(inner, bg=WHITE)
        grid.pack(fill="x", pady=(14, 0))
        details = [("Name", profile["full_name"]), ("Email", profile["email"]), ("Phone", profile["phone"]),
                   ("License No.", profile["license_number"]), ("Vehicle No.", profile["vehicle_number"]),
                   ("Model", profile["model"]), ("Taxi Type", profile["taxi_type"])]
        for i, (label, value) in enumerate(details):
            r, c = divmod(i, 3)
            grid.columnconfigure(c, weight=1, uniform="prof")
            box = tk.Frame(grid, bg=WHITE)
            box.grid(row=r, column=c, sticky="w", pady=6, padx=(0, 20))
            tk.Label(box, text=label.upper(), font=font(8, "bold"), fg=MUTED, bg=WHITE).pack(anchor="w")
            tk.Label(box, text=value, font=font(11, "bold"), fg=DARK, bg=WHITE).pack(anchor="w")

    def _paint_availability(self):
        if self.available:
            self.avail_btn.config(text="Status: AVAILABLE  (click to go offline)", bg=GREEN,
                                  activebackground="#25995F", fg="white")
            self.avail_btn._bg, self.avail_btn._hover = GREEN, "#25995F"
        else:
            self.avail_btn.config(text="Status: OFFLINE  (click to go online)", bg=RED,
                                  activebackground="#C93A3F", fg="white")
            self.avail_btn._bg, self.avail_btn._hover = RED, "#C93A3F"
        self.avail_btn.config(activeforeground="white")

    @db_guard
    def toggle_availability(self):
        self.available = not self.available
        self.db.set_availability(self.user["driver_id"], self.available)
        self._paint_availability()
        state = "online - customers can now book you" if self.available else "offline - you will not receive new requests"
        messagebox.showinfo("Status updated", f"You are now {state}.")

    # --------------------------------------------------------------- Bookings
    def page_bookings(self, parent):
        self.page_title(parent, "Booking Requests", "Accept or reject requests from customers.")
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        HoverButton(bar, "Accept Booking", self.accept, bg=GREEN, fg="white", hover="#25995F").pack(side="left")
        HoverButton(bar, "Reject Booking", self.reject, bg=RED, fg="white", hover="#C93A3F").pack(side="left", padx=8)
        HoverButton(bar, "Refresh", self.load_bookings, bg=DARK, fg="white", hover="#363D52").pack(side="right")
        frame, self.tree = make_table(parent, [
            ("ID", 50, "center"), ("Customer", 150, "w"), ("Phone", 110, "center"), ("Pickup", 150, "w"),
            ("Drop", 150, "w"), ("Date", 140, "center"), ("Fare", 100, "e"), ("Status", 100, "center")],
            height=15)
        frame.pack(fill="both", expand=True)
        self.load_bookings()

    @db_guard
    def load_bookings(self):
        clear_table(self.tree)
        self.rows = {}
        for b in self.db.driver_bookings(self.user["driver_id"]):
            self.rows[str(b["booking_id"])] = b
            self.tree.insert("", "end", iid=str(b["booking_id"]), tags=(b["booking_status"],), values=(
                b["booking_id"], b["customer_name"], b["phone"], b["pickup_location"], b["drop_location"],
                b["booking_date"].strftime("%d %b %Y %H:%M"), rs(b["fare"]), b["booking_status"]))

    def _pending_selection(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No booking selected", "Please select a booking from the table first.")
            return None
        b = self.rows[sel[0]]
        if b["booking_status"] != "Pending":
            messagebox.showwarning("Already handled",
                                   f"This booking is already {b['booking_status'].lower()}.")
            return None
        return b

    @db_guard
    def accept(self):
        b = self._pending_selection()
        if b and messagebox.askyesno("Accept booking",
                                     f"Accept booking #{b['booking_id']} from {b['customer_name']}?\n"
                                     f"{b['pickup_location']} \u2192 {b['drop_location']}"):
            self.db.update_booking_status(b["booking_id"], "Confirmed")
            messagebox.showinfo("Booking confirmed", "The booking is confirmed. The customer has been notified.")
            self.load_bookings()

    @db_guard
    def reject(self):
        b = self._pending_selection()
        if b and messagebox.askyesno("Reject booking", f"Reject booking #{b['booking_id']}?"):
            self.db.update_booking_status(b["booking_id"], "Rejected")
            messagebox.showinfo("Booking rejected", "The booking has been rejected.")
            self.load_bookings()
