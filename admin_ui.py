"""admin_ui.py - Admin dashboard: manage customers/bookings, view drivers, generate reports."""
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from base_ui import Dashboard
from theme import (YELLOW, DARK, BG, WHITE, TEXT, MUTED, BORDER, GREEN, BLUE, PURPLE, RED,
                   font, HoverButton, Card, stat_row, make_table, clear_table)
from utils import rs, db_guard

REPORT_TYPES = ["Booking Summary", "Revenue Report", "Driver Performance"]


class AdminDashboard(Dashboard):
    NAV = [("Overview", "page_home"), ("Manage Customers", "page_customers"),
           ("Driver Details", "page_drivers"), ("Manage Bookings", "page_bookings"),
           ("Reports", "page_reports")]

    # -------------------------------------------------------------- Overview
    @db_guard
    def page_home(self, parent):
        self.page_title(parent, 
                        "Admin Overview", "A quick look at how the platform is doing.")
        s = self.db.admin_stats()
        stat_row(parent, [("Customers", int(s["customers"]), BLUE), ("Drivers", int(s["drivers"]), YELLOW),
                          ("Total Bookings", int(s["bookings"]), GREEN), ("Revenue", rs(s["revenue"]), PURPLE)])
        card = Card(parent)
        card.pack(fill="both", expand=True)
        tk.Label(card, text="Bookings by status", font=font(14, "bold"), fg=DARK, bg=WHITE).pack(
            anchor="w", padx=24, pady=(18, 8))
        frame, tree = make_table(card, [("Status", 200, "w"), ("Bookings", 120, "center"),
                                        ("Total Value", 160, "e")], height=6)
        frame.pack(fill="x", padx=24, pady=(0, 20))
        for r in self.db.booking_status_counts():
            tree.insert("", "end", tags=(r["booking_status"],),
                        values=(r["booking_status"], r["total"], rs(r["value"])))

    # ------------------------------------------------------------- Customers
    def page_customers(self, parent):
        self.page_title(parent, "Manage Customers", "Search, review and remove customer accounts.")
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        tk.Label(bar, text="Search:", font=font(10, "bold"), fg=MUTED, bg=BG).pack(side="left")
        self.search_var = tk.StringVar()
        entry = tk.Entry(bar, textvariable=self.search_var, font=font(11), relief="flat", bg=WHITE, fg=TEXT,
                         highlightthickness=1, highlightbackground=BORDER, highlightcolor=YELLOW, width=28)
        entry.pack(side="left", padx=8, ipady=5)
        self.search_var.trace_add("write", lambda *a: self.load_customers())
        HoverButton(bar, "Delete Customer", self.delete_customer, bg=RED, fg="white", hover="#C93A3F").pack(side="right")
        frame, self.cust_tree = make_table(parent, [
            ("ID", 60, "center"), ("Name", 200, "w"), ("Email", 240, "w"), ("Phone", 130, "center"),
            ("Joined", 150, "center")], height=15)
        frame.pack(fill="both", expand=True)
        self.load_customers()

    @db_guard
    def load_customers(self):
        clear_table(self.cust_tree)
        term = self.search_var.get().strip().lower()
        for c in self.db.list_customers():
            if term and term not in c["full_name"].lower() and term not in c["email"].lower():
                continue
            self.cust_tree.insert("", "end", iid=str(c["user_id"]), values=(
                c["user_id"], c["full_name"], c["email"], c["phone"], c["created_at"].strftime("%d %b %Y")))

    @db_guard
    def delete_customer(self):
        sel = self.cust_tree.selection()
        if not sel:
            messagebox.showwarning("No customer selected", "Please select a customer first.")
            return
        name = self.cust_tree.item(sel[0], "values")[1]
        if messagebox.askyesno("Delete customer",
                               f"Delete {name}?\nTheir bookings, payments and ratings will also be removed.\n"
                               "This cannot be undone.", icon="warning"):
            self.db.delete_user(int(sel[0]))
            messagebox.showinfo("Deleted", f"{name} has been removed.")
            self.load_customers()

    # --------------------------------------------------------------- Drivers
    def page_drivers(self, parent):
        self.page_title(parent, "Driver Details", "Drivers, their taxis, trips, earnings and ratings.")
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        HoverButton(bar, "Refresh", self.load_drivers, bg=DARK, fg="white", hover="#363D52").pack(side="right")
        frame, self.drv_tree = make_table(parent, [
            ("ID", 45, "center"), ("Name", 140, "w"), ("Phone", 100, "center"), ("License", 90, "center"),
            ("Vehicle", 105, "center"), ("Model", 105, "w"), ("Type", 80, "center"), ("Status", 80, "center"),
            ("Trips", 55, "center"), ("Earnings", 100, "e"), ("Rating", 65, "center")], height=15)
        frame.pack(fill="both", expand=True)
        self.load_drivers()

    @db_guard
    def load_drivers(self):
        clear_table(self.drv_tree)
        for d in self.db.list_drivers():
            rating = f"{d['rating']:.1f} \u2605" if float(d["rating"]) else "-"
            self.drv_tree.insert("", "end", values=(
                d["driver_id"], d["full_name"], d["phone"], d["license_number"], d["vehicle_number"],
                d["model"], d["taxi_type"], "Available" if d["availability"] else "Offline",
                d["trips"], rs(d["earnings"]), rating))

    # -------------------------------------------------------------- Bookings
    def page_bookings(self, parent):
        self.page_title(parent, "Manage Bookings", "Monitor every booking and cancel when needed.")
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        tk.Label(bar, text="Status:", font=font(10, "bold"), fg=MUTED, bg=BG).pack(side="left")
        self.status_filter = ttk.Combobox(bar, values=["All", "Pending", "Confirmed", "Completed",
                                                       "Cancelled", "Rejected"], state="readonly",
                                          width=14, font=font(10))
        self.status_filter.set("All")
        self.status_filter.pack(side="left", padx=8)
        self.status_filter.bind("<<ComboboxSelected>>", lambda e: self.load_bookings())
        HoverButton(bar, "Cancel Booking", self.cancel_booking, bg=RED, fg="white", hover="#C93A3F").pack(side="right")
        frame, self.book_tree = make_table(parent, [
            ("ID", 50, "center"), ("Customer", 140, "w"), ("Driver", 140, "w"), ("Pickup", 130, "w"),
            ("Drop", 130, "w"), ("Date", 135, "center"), ("Fare", 95, "e"), ("Status", 95, "center")],
            height=15)
        frame.pack(fill="both", expand=True)
        self.load_bookings()

    @db_guard
    def load_bookings(self):
        clear_table(self.book_tree)
        self.booking_rows = {}
        for b in self.db.all_bookings(self.status_filter.get()):
            self.booking_rows[str(b["booking_id"])] = b
            self.book_tree.insert("", "end", iid=str(b["booking_id"]), tags=(b["booking_status"],), values=(
                b["booking_id"], b["customer_name"], b["driver_name"], b["pickup_location"],
                b["drop_location"], b["booking_date"].strftime("%d %b %Y %H:%M"), rs(b["fare"]),
                b["booking_status"]))

    @db_guard
    def cancel_booking(self):
        sel = self.book_tree.selection()
        if not sel:
            messagebox.showwarning("No booking selected", "Please select a booking first.")
            return
        b = self.booking_rows[sel[0]]
        if b["booking_status"] not in ("Pending", "Confirmed"):
            messagebox.showwarning("Cannot cancel", f"A {b['booking_status'].lower()} booking cannot be cancelled.")
            return
        if messagebox.askyesno("Cancel booking", f"Cancel booking #{b['booking_id']} for {b['customer_name']}?"):
            self.db.update_booking_status(b["booking_id"], "Cancelled")
            messagebox.showinfo("Cancelled", "The booking has been cancelled.")
            self.load_bookings()

    # --------------------------------------------------------------- Reports
    def page_reports(self, parent):
        self.page_title(parent, "Reports", "Generate a report, save it to the database or export it as a text file.")
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        self.report_type = ttk.Combobox(bar, values=REPORT_TYPES, state="readonly", width=24, font=font(11))
        self.report_type.set(REPORT_TYPES[0])
        self.report_type.pack(side="left", ipady=3)
        HoverButton(bar, "Generate Report", self.generate_report, size=11, pady=7).pack(side="left", padx=10)
        HoverButton(bar, "Export to File", self.export_report, bg=DARK, fg="white", hover="#363D52",
                    size=11, pady=7).pack(side="right")
        card = Card(parent)
        card.pack(fill="both", expand=True)
        self.report_text = tk.Text(card, font=("Consolas", 11), relief="flat", bg=WHITE, fg=TEXT,
                                   padx=20, pady=16, wrap="word", state="disabled")
        self.report_text.pack(fill="both", expand=True)

    def _show_report(self, text):
        self.report_text.config(state="normal")
        self.report_text.delete("1.0", "end")
        self.report_text.insert("1.0", text)
        self.report_text.config(state="disabled")

    @db_guard
    def generate_report(self):
        kind = self.report_type.get()
        now = datetime.now().strftime("%d %b %Y, %H:%M")
        lines = [f"TAXI BOOKING SYSTEM - {kind.upper()}", f"Generated: {now}", "=" * 56, ""]
        if kind == "Booking Summary":
            lines.append(f"{'Status':<14}{'Bookings':>10}{'Value':>18}")
            lines.append("-" * 42)
            total = 0
            for r in self.db.booking_status_counts():
                lines.append(f"{r['booking_status']:<14}{r['total']:>10}{rs(r['value']):>18}")
                total += r["total"]
            lines += ["-" * 42, f"{'TOTAL':<14}{total:>10}"]
        elif kind == "Revenue Report":
            lines.append(f"{'Method':<14}{'Payments':>10}{'Total':>18}")
            lines.append("-" * 42)
            grand = 0
            for r in self.db.revenue_by_method():
                lines.append(f"{r['payment_method']:<14}{r['payments']:>10}{rs(r['total']):>18}")
                grand += float(r["total"])
            lines += ["-" * 42, f"{'TOTAL REVENUE':<24}{rs(grand):>18}"]
        else:
            lines.append(f"{'Driver':<22}{'Trips':>6}{'Earnings':>16}{'Rating':>9}")
            lines.append("-" * 53)
            for d in self.db.list_drivers():
                rating = f"{float(d['rating']):.1f}" if float(d["rating"]) else "-"
                lines.append(f"{d['full_name']:<22}{d['trips']:>6}{rs(d['earnings']):>16}{rating:>9}")
        text = "\n".join(lines)
        self._show_report(text)
        self.db.save_report(self.user["user_id"], kind, text)
        messagebox.showinfo("Report generated", f"{kind} generated and saved successfully.")

    def export_report(self):
        text = self.report_text.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("Nothing to export", "Please generate a report first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text file", "*.txt")],
                                            initialfile="taxi_report.txt")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            messagebox.showinfo("Exported", f"Report saved to:\n{path}")
