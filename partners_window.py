"""
partners_window.py - the Partners sub-window.

Features:
    - list all partners (table)
    - add / edit / delete a partner (with validation)
    - import partners from Excel or CSV (with validation)
    - export partners to Excel or CSV
    - "Show invoices" button -> invoices of the selected partner
      -> "Show items" -> items of the invoice -> "Show product"

This file is a good TEMPLATE for the Products / Invoices / Invoice items windows:
copy it and change the fields, the validation and the database functions.
"""

import sqlite3
from tkinter import *
from tkinter import ttk, messagebox, filedialog

import pandas as pd

import database as db
from validation import (is_empty, is_valid_email, is_valid_phone,
                        is_valid_tax_number, check_columns)
from common import make_table, fill_table, selected_values, format_money, show_invoice_items


# --------------------------------------------------------------------------
# Validation (used both for the form AND for importing)
# --------------------------------------------------------------------------

def validate_partner(name, email, phone, address, tax_number):
    """Return a list of error messages. Empty list = everything is OK."""
    errors = []
    if is_empty(name):
        errors.append("Name is required.")
    elif len(str(name).strip()) < 2:
        errors.append("Name must be at least 2 characters.")

    if is_empty(email):
        errors.append("Email is required.")
    elif not is_valid_email(email):
        errors.append("Email format is not valid (example: info@company.hu).")

    # phone is optional, but if it's filled it must look like a phone number
    if not is_empty(phone) and not is_valid_phone(phone):
        errors.append("Phone may only contain digits, spaces, +, - and ( ).")

    if is_empty(address):
        errors.append("Address is required.")

    if is_empty(tax_number):
        errors.append("Tax number is required.")
    elif not is_valid_tax_number(tax_number):
        errors.append("Tax number must look like 12345678-2-09.")
    return errors


# --------------------------------------------------------------------------
# The window
# --------------------------------------------------------------------------

class PartnersWindow:

    FIELDS = [("name", "Name / Név *"),
              ("email", "Email *"),
              ("phone", "Phone / Telefon"),
              ("address", "Address / Cím *"),
              ("tax_number", "Tax number / Adószám *")]

    def __init__(self, parent, conn):
        self.conn = conn
        self.selected_id = None

        self.win = Toplevel(parent)
        self.win.title("Partners / Partnerek")
        self.win.geometry("900x600")

        Label(self.win, text="Partners", font="Arial 16 bold").pack(pady=5)

        # ---------- form ----------
        form = Frame(self.win)
        form.pack(padx=10, pady=5, fill=X)

        self.entries = {}
        for i, (key, text) in enumerate(self.FIELDS):
            Label(form, text=text).grid(row=i // 2, column=(i % 2) * 2, sticky=E, padx=5, pady=3)
            e = Entry(form, width=35)
            e.grid(row=i // 2, column=(i % 2) * 2 + 1, sticky=W, padx=5, pady=3)
            self.entries[key] = e

        Label(form, text="* required", fg="gray").grid(row=3, column=3, sticky=E)

        # ---------- buttons ----------
        buttons = Frame(self.win)
        buttons.pack(pady=5)
        Button(buttons, text="Add / Hozzáadás", width=16, command=self.add).grid(row=0, column=0, padx=3)
        Button(buttons, text="Save changes / Mentés", width=18, command=self.update).grid(row=0, column=1, padx=3)
        Button(buttons, text="Delete / Törlés", width=14, command=self.delete).grid(row=0, column=2, padx=3)
        Button(buttons, text="Clear form", width=12, command=self.clear_form).grid(row=0, column=3, padx=3)
        Button(buttons, text="Show invoices / Számlák", width=20, command=self.show_invoices).grid(row=0, column=4, padx=3)

        buttons2 = Frame(self.win)
        buttons2.pack(pady=2)
        Button(buttons2, text="Import (Excel/CSV)", width=18, command=self.import_file).grid(row=0, column=0, padx=3)
        Button(buttons2, text="Export (Excel/CSV)", width=18, command=self.export_file).grid(row=0, column=1, padx=3)

        # ---------- table ----------
        self.tree = make_table(self.win,
                               columns=("id", "name", "email", "phone", "address", "tax_number"),
                               headings=("ID", "Name", "Email", "Phone", "Address", "Tax number"),
                               widths=(40, 170, 170, 120, 200, 110))
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        self.status = Label(self.win, text="", fg="gray")
        self.status.pack(pady=3)

        self.refresh()

    # ---------- helpers ----------
    def refresh(self):
        rows = db.select_all(self.conn, "partners")
        fill_table(self.tree, rows)
        self.status.config(text=f"{len(rows)} partner(s)")

    def form_values(self):
        return [self.entries[key].get().strip() for key, _ in self.FIELDS]

    def clear_form(self):
        for e in self.entries.values():
            e.delete(0, END)
        self.selected_id = None
        self.tree.selection_remove(self.tree.selection())

    def on_select(self, event):
        values = selected_values(self.tree)
        if values is None:
            return
        self.selected_id = values[0]
        for i, (key, _) in enumerate(self.FIELDS):
            self.entries[key].delete(0, END)
            self.entries[key].insert(0, str(values[i + 1]))

    def show_errors(self, errors):
        messagebox.showerror("Invalid data / Hibás adat", "\n".join(errors), parent=self.win)

    # ---------- add / edit / delete ----------
    def add(self):
        values = self.form_values()
        errors = validate_partner(*values)
        if errors:
            self.show_errors(errors)
            return
        try:
            db.insert_partner(self.conn, tuple(values))
        except sqlite3.IntegrityError:
            self.show_errors(["A partner with this tax number already exists."])
            return
        self.clear_form()
        self.refresh()
        messagebox.showinfo("Saved / Mentve", "Partner added.", parent=self.win)

    def update(self):
        if self.selected_id is None:
            messagebox.showwarning("No selection", "Select a partner in the table first.", parent=self.win)
            return
        values = self.form_values()
        errors = validate_partner(*values)
        if errors:
            self.show_errors(errors)
            return
        try:
            db.update_partner(self.conn, tuple(values) + (self.selected_id,))
        except sqlite3.IntegrityError:
            self.show_errors(["Another partner already has this tax number."])
            return
        self.clear_form()
        self.refresh()
        messagebox.showinfo("Saved / Mentve", "Partner updated.", parent=self.win)

    def delete(self):
        if self.selected_id is None:
            messagebox.showwarning("No selection", "Select a partner in the table first.", parent=self.win)
            return
        answer = messagebox.askokcancel("Alert! / Figyelem!",
                                        "Delete the selected partner? / Biztosan törli?",
                                        parent=self.win)
        if not answer:
            return
        try:
            db.delete_partner(self.conn, self.selected_id)
        except sqlite3.IntegrityError:
            messagebox.showerror("Cannot delete",
                                 "This partner still has invoices.\nDelete their invoices first.",
                                 parent=self.win)
            return
        self.clear_form()
        self.refresh()

    # ---------- related rows (foreign key) ----------
    def show_invoices(self):
        values = selected_values(self.tree)
        if values is None:
            messagebox.showwarning("No selection", "Select a partner first.", parent=self.win)
            return
        partner_id, partner_name = values[0], values[1]

        win = Toplevel(self.win)
        win.title(f"Invoices of {partner_name} / Számlák")
        win.geometry("650x350")
        Label(win, text=f"Invoices of {partner_name}", font="Arial 14 bold").pack(pady=5)

        tree = make_table(win,
                          columns=("id", "number", "issue", "due", "status", "total"),
                          headings=("ID", "Invoice #", "Issue date", "Due date", "Status", "Grand total"),
                          widths=(40, 120, 100, 100, 80, 130))
        rows = db.select_invoices_by_partner(self.conn, partner_id)
        # row = (id, invoice_number, issue_date, due_date, status, grand_total)
        fill_table(tree, [r[:5] + (format_money(r[5]),) for r in rows])
        if not rows:
            Label(win, text="This partner has no invoices yet.", fg="gray").pack()

        def open_items():
            v = selected_values(tree)
            if v is None:
                messagebox.showwarning("No selection", "Select an invoice first.", parent=win)
                return
            show_invoice_items(win, self.conn, v[0])

        Button(win, text="Show items / Tételek", command=open_items).pack(pady=5)

    # ---------- export ----------
    def export_file(self):
        path = filedialog.asksaveasfilename(parent=self.win,
                                            title="Export partners",
                                            defaultextension=".xlsx",
                                            initialfile="partners.xlsx",
                                            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv")])
        if not path:
            return
        df = pd.read_sql_query("SELECT * FROM partners", self.conn)
        if path.lower().endswith(".csv"):
            df.to_csv(path, index=False)
        else:
            df.to_excel(path, index=False)
        messagebox.showinfo("Information / Információ",
                            f"Successful export / Sikeres exportálás\n{len(df)} rows saved.",
                            parent=self.win)

    # ---------- import ----------
    def import_file(self):
        path = filedialog.askopenfilename(parent=self.win,
                                          title="File select / File kiválasztása",
                                          filetypes=[("Excel or CSV", "*.xlsx *.csv"),
                                                     ("Excel files", "*.xlsx"),
                                                     ("CSV files", "*.csv")])
        if not path:
            return
        try:
            if path.lower().endswith(".csv"):
                df = pd.read_csv(path, dtype=str)
            else:
                df = pd.read_excel(path, dtype=str)
        except Exception as ex:
            messagebox.showerror("Import error", f"Could not read the file:\n{ex}", parent=self.win)
            return

        ok, errors = import_partners(self.conn, df)
        if not ok:
            shown = errors[:15]
            if len(errors) > 15:
                shown.append(f"... and {len(errors) - 15} more problem(s).")
            messagebox.showerror("Import failed - nothing was saved",
                                 "\n".join(shown), parent=self.win)
            return
        self.refresh()
        messagebox.showinfo("Import / Importálás", f"{len(df)} partner(s) imported.", parent=self.win)


def import_partners(conn, df):
    """Validate a DataFrame and insert it. All-or-nothing:
    if ANY row has a problem, nothing is inserted.
    Returns (True, []) or (False, [error messages])."""
    df.columns = [str(c).strip() for c in df.columns]

    # 1) column check: too many / too few columns
    errors = check_columns(df.columns, db.PARTNER_COLUMNS)
    if errors:
        return False, errors
    if len(df) == 0:
        return False, ["The file has no rows."]

    # 2) row check (row numbers as the user sees them in Excel: header = row 1)
    existing_tax = {str(r[5]) for r in db.select_all(conn, "partners")}
    seen_tax = set()
    clean_rows = []
    for i, row in df.iterrows():
        values = ["" if pd.isna(row[c]) else str(row[c]).strip() for c in db.PARTNER_COLUMNS]
        row_errors = validate_partner(*values)
        tax = values[4]
        if tax in existing_tax:
            row_errors.append(f"tax number {tax} already exists in the database.")
        elif tax in seen_tax:
            row_errors.append(f"tax number {tax} appears twice in the file.")
        seen_tax.add(tax)

        for e in row_errors:
            errors.append(f"Row {i + 2}: {e}")
        clean_rows.append(tuple(values))

    if errors:
        return False, errors

    # 3) everything is valid -> insert
    for values in clean_rows:
        db.insert_partner(conn, values)
    return True, []
