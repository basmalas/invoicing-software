import sqlite3
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
from part2_utils import ForeignRecordsWindow, export_query_to_excel

DB_NAME = "invoicing.db"
VALID_STATUSES = {"Draft", "Issued", "Paid", "Overdue"}

class InvoicesWindow(tk.Toplevel):
    def __init__(self, parent=None, db_path=DB_NAME, open_items_callback=None):
        super().__init__(parent)
        self.db_path = db_path
        self.open_items_callback = open_items_callback
        self.title("Invoices Management")
        self.geometry("960x560")

        self.selected_invoice_id = None
        self.partners_map = {}

        self._build_ui()
        self.load_partners_dropdown()
        self.clear_form()      # fills the partner dropdown default (dropdown is loaded now)
        self.load_invoices()

    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _build_ui(self):
        filter_frame = tk.Frame(self, padx=10, pady=8)
        filter_frame.pack(fill="x")

        tk.Label(filter_frame, text="Search (Invoice # / Partner):").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.load_invoices())
        tk.Entry(filter_frame, textvariable=self.search_var, width=24).pack(side="left", padx=6)

        tk.Label(filter_frame, text="Status:").pack(side="left", padx=(10, 4))
        self.status_filter = ttk.Combobox(
            filter_frame,
            values=["All", "Draft", "Issued", "Paid", "Overdue"],
            state="readonly",
            width=11
        )
        self.status_filter.set("All")
        self.status_filter.bind("<<ComboboxSelected>>", lambda *_: self.load_invoices())
        self.status_filter.pack(side="left")

        tk.Button(filter_frame, text="Export Excel", command=self.export_excel).pack(side="right", padx=4)
        tk.Button(filter_frame, text="Import Excel", command=self.import_excel).pack(side="right", padx=4)

        form_frame = tk.LabelFrame(self, text="Invoice Header", padx=10, pady=10)
        form_frame.pack(fill="x", padx=10, pady=5)

        form_frame.columnconfigure(1, weight=1)
        form_frame.columnconfigure(3, weight=1)

        tk.Label(form_frame, text="Invoice Number:*").grid(row=0, column=0, sticky="w", padx=5, pady=4)
        self.inv_num_entry = tk.Entry(form_frame, width=18)
        self.inv_num_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=4)

        tk.Label(form_frame, text="Partner:*").grid(row=0, column=2, sticky="w", padx=5, pady=4)
        self.partner_combo = ttk.Combobox(form_frame, state="readonly", width=24)
        self.partner_combo.grid(row=0, column=3, sticky="ew", padx=5, pady=4)

        tk.Label(form_frame, text="Status:*").grid(row=2, column=0, sticky="w", padx=5, pady=4)
        self.status_combo = ttk.Combobox(
            form_frame,
            values=["Draft", "Issued", "Paid", "Overdue"],
            state="readonly",
            width=12
        )
        self.status_combo.set("Draft")
        self.status_combo.grid(row=2, column=1, sticky="ew", padx=5, pady=4)

        tk.Label(form_frame, text="Issue Date (YYYY-MM-DD):*").grid(row=1, column=0, sticky="w", padx=5, pady=4)
        self.issue_entry = tk.Entry(form_frame, width=18)
        self.issue_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=4)

        tk.Label(form_frame, text="Due Date (YYYY-MM-DD):*").grid(row=1, column=2, sticky="w", padx=5, pady=4)
        self.due_entry = tk.Entry(form_frame, width=18)
        self.due_entry.grid(row=1, column=3, sticky="ew", padx=5, pady=4)

        btn_frame = tk.Frame(self, padx=10, pady=5)
        btn_frame.pack(fill="x")

        tk.Button(btn_frame, text="Create Invoice", width=13, command=self.add_invoice).pack(side="left", padx=3)
        tk.Button(btn_frame, text="Update Invoice", width=13, command=self.update_invoice).pack(side="left", padx=3)
        tk.Button(btn_frame, text="Delete Invoice", width=13, command=self.delete_invoice).pack(side="left", padx=3)
        tk.Button(btn_frame, text="Clear", width=8, command=self.clear_form).pack(side="left", padx=3)

        tk.Button(
            btn_frame,
            text="Manage Invoice Items",
            font=("Arial", 9, "bold"),
            padx=10,
            command=self.open_invoice_items
        ).pack(side="right", padx=3)

        tk.Button(
            btn_frame,
            text="View Partner Info",
            font=("Arial", 9, "bold"),
            padx=10,
            command=self.show_linked_partner
        ).pack(side="right", padx=3)

        table_frame = tk.Frame(self, padx=10, pady=5)
        table_frame.pack(fill="both", expand=True)

        cols = ("id", "invoice_number", "partner", "issue_date", "due_date", "status", "total")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings")

        headers = {
            "id": ("ID", 45),
            "invoice_number": ("Invoice #", 130),
            "partner": ("Partner", 240),
            "issue_date": ("Issue Date", 105),
            "due_date": ("Due Date", 105),
            "status": ("Status", 95),
            "total": ("Total (Ft)", 110),
        }
        for col, (text, width) in headers.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor="center" if col not in ("partner", "total") else "w")
        self.tree.column("total", anchor="e")

        sb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)
        self.tree.bind("<Double-1>", lambda _e: self.open_invoice_items())

        self.clear_form()

    def load_partners_dropdown(self):
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, name FROM partners ORDER BY name ASC")
            rows = cur.fetchall()
        self.partners_map = {f"{r[0]} - {r[1]}": r[0] for r in rows}
        self.partner_combo["values"] = list(self.partners_map.keys())

    def _generate_next_invoice_number(self):
        year = datetime.now().year
        with self._get_conn() as conn:
            cur = conn.cursor()
            # MAX(id) instead of COUNT(*): after deleting an invoice, COUNT would
            # give a number that already exists
            cur.execute("SELECT IFNULL(MAX(id), 0) FROM invoices")
            count = cur.fetchone()[0] + 1
        return f"INV-{year}-{count:04d}"

    def _validate_inputs(self):
        inv_num = self.inv_num_entry.get().strip()
        partner_label = self.partner_combo.get().strip()
        issue_date = self.issue_entry.get().strip()
        due_date = self.due_entry.get().strip()
        status = self.status_combo.get().strip()

        if not inv_num or not partner_label or not issue_date or not due_date:
            messagebox.showwarning("Validation Error", "All fields marked with * are required.")
            return None

        partner_id = self.partners_map.get(partner_label)
        if not partner_id:
            messagebox.showwarning("Validation Error", "Please select a valid partner.")
            return None

        try:
            d_issue = datetime.strptime(issue_date, "%Y-%m-%d")
            d_due = datetime.strptime(due_date, "%Y-%m-%d")
            if d_due < d_issue:
                messagebox.showwarning("Validation Error", "Due Date cannot be earlier than Issue Date.")
                return None
        except ValueError:
            messagebox.showwarning("Validation Error", "Dates must follow YYYY-MM-DD format.")
            return None

        return inv_num, partner_id, issue_date, due_date, status

    def load_invoices(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        search = f"%{self.search_var.get().strip()}%"
        status_filter = self.status_filter.get()

        sql = """
            SELECT
                i.id,
                i.invoice_number,
                p.id || ' - ' || p.name AS partner_label,
                i.issue_date,
                i.due_date,
                i.status,
                COALESCE(SUM(ii.quantity * ii.unit_price), 0) AS total_amount
            FROM invoices i
            JOIN partners p ON i.partner_id = p.id
            LEFT JOIN invoice_items ii ON i.id = ii.invoice_id
            WHERE (i.invoice_number LIKE ? OR p.name LIKE ?)
        """
        params = [search, search]

        if status_filter != "All":
            sql += " AND i.status = ?"
            params.append(status_filter)

        sql += " GROUP BY i.id ORDER BY i.id DESC"

        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            for row in cur.fetchall():
                self.tree.insert("", "end", values=(
                    row[0], row[1], row[2], row[3], row[4], row[5], f"{row[6]:.2f}"
                ))

    def add_invoice(self):
        data = self._validate_inputs()
        if not data:
            return
        try:
            with self._get_conn() as conn:
                conn.execute(
                    "INSERT INTO invoices (invoice_number, partner_id, issue_date, due_date, status) VALUES (?, ?, ?, ?, ?)",
                    data
                )
            self.clear_form()
            self.load_invoices()
        except sqlite3.IntegrityError:
            messagebox.showerror("Database Error", "Invoice number must be unique.")

    def update_invoice(self):
        if not self.selected_invoice_id:
            messagebox.showinfo("Selection Needed", "Select an invoice first.")
            return
        data = self._validate_inputs()
        if not data:
            return
        try:
            with self._get_conn() as conn:
                conn.execute(
                    "UPDATE invoices SET invoice_number=?, partner_id=?, issue_date=?, due_date=?, status=? WHERE id=?",
                    (*data, self.selected_invoice_id)
                )
            self.clear_form()
            self.load_invoices()
        except sqlite3.IntegrityError:
            messagebox.showerror("Database Error", "Invoice number must be unique.")

    def delete_invoice(self):
        if not self.selected_invoice_id:
            messagebox.showinfo("Selection Needed", "Select an invoice to delete.")
            return
        if not messagebox.askyesno("Confirm Delete", "Delete this invoice and all its line items?"):
            return
        with self._get_conn() as conn:
            conn.execute("DELETE FROM invoices WHERE id=?", (self.selected_invoice_id,))
        self.clear_form()
        self.load_invoices()

    def show_linked_partner(self):
        if not self.selected_invoice_id:
            messagebox.showinfo("Selection Needed", "Select an invoice to view its partner.")
            return

        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT p.id, p.name, p.tax_number, p.email, p.address
                FROM partners p
                JOIN invoices i ON p.id = i.partner_id
                WHERE i.id = ?
                """,
                (self.selected_invoice_id,)
            )
            rows = cur.fetchall()

        ForeignRecordsWindow(
            self,
            f"Partner for Invoice ID #{self.selected_invoice_id}",
            ("partner_id", "name", "tax_number", "email", "address"),
            rows
        )

    def open_invoice_items(self):
        if not self.selected_invoice_id:
            messagebox.showinfo("No Invoice Selected", "Please select an invoice first to view or add items.")
            return

        if self.open_items_callback:
            self.open_items_callback(int(self.selected_invoice_id), on_close_callback=self.load_invoices)
        else:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT ii.id, pr.name AS product, pr.sku, ii.quantity, ii.unit_price,
                           ROUND(ii.quantity * ii.unit_price, 2) AS subtotal
                    FROM invoice_items ii
                    JOIN products pr ON ii.product_id = pr.id
                    WHERE ii.invoice_id = ?
                    """,
                    (self.selected_invoice_id,)
                )
                rows = cur.fetchall()

            ForeignRecordsWindow(
                self,
                f"Items on Invoice ID #{self.selected_invoice_id}",
                ("item_id", "product", "sku", "quantity", "unit_price", "subtotal"),
                rows
            )

    def export_excel(self):
        export_query_to_excel(
            self.db_path,
            "SELECT invoice_number, partner_id, issue_date, due_date, status FROM invoices ORDER BY id",
            ["invoice_number", "partner_id", "issue_date", "due_date", "status"],
            "invoices_export.xlsx"
        )

    def import_excel(self):
        path = filedialog.askopenfilename(filetypes=[("Excel Files", "*.xlsx *.xls")])
        if not path:
            return

        required_cols = ["invoice_number", "partner_id", "issue_date", "due_date", "status"]
        try:
            df = pd.read_excel(path)
        except Exception as e:
            messagebox.showerror("File Error", f"Could not read Excel file:\n{e}")
            return

        actual_cols = [str(c).strip().lower() for c in df.columns]
        if actual_cols != required_cols:
            messagebox.showerror(
                "Import Validation Failed",
                f"Invalid columns.\nExpected exact columns: {required_cols}\nFound: {actual_cols}"
            )
            return

        df.columns = required_cols
        valid_partner_ids = set(self.partners_map.values())
        valid_rows = []

        for idx, row in df.iterrows():
            row_num = idx + 2
            inv_num = "" if pd.isna(row["invoice_number"]) else str(row["invoice_number"]).strip()
            status = "" if pd.isna(row["status"]) else str(row["status"]).strip()

            if not inv_num or pd.isna(row["partner_id"]) or not status:
                messagebox.showerror("Import Validation Failed", f"Row {row_num}: Missing mandatory fields.")
                return

            try:
                partner_id = int(row["partner_id"])
            except (ValueError, TypeError):
                messagebox.showerror("Import Validation Failed", f"Row {row_num}: 'partner_id' must be an integer.")
                return

            if partner_id not in valid_partner_ids:
                messagebox.showerror("Import Validation Failed", f"Row {row_num}: partner_id {partner_id} does not exist in partners table.")
                return

            if status not in VALID_STATUSES:
                messagebox.showerror("Import Validation Failed", f"Row {row_num}: Status '{status}' must be one of {sorted(VALID_STATUSES)}.")
                return

            try:
                issue_str = str(row["issue_date"])[:10]
                due_str = str(row["due_date"])[:10]
                d_issue = datetime.strptime(issue_str, "%Y-%m-%d")
                d_due = datetime.strptime(due_str, "%Y-%m-%d")
                if d_due < d_issue:
                    messagebox.showerror("Import Validation Failed", f"Row {row_num}: due_date cannot be earlier than issue_date.")
                    return
            except ValueError:
                messagebox.showerror("Import Validation Failed", f"Row {row_num}: Dates must be YYYY-MM-DD.")
                return

            valid_rows.append((inv_num, partner_id, issue_str, due_str, status))

        try:
            with self._get_conn() as conn:
                conn.executemany(
                    "INSERT INTO invoices (invoice_number, partner_id, issue_date, due_date, status) VALUES (?, ?, ?, ?, ?)",
                    valid_rows
                )
            self.load_invoices()
            messagebox.showinfo("Import Complete", f"Successfully imported {len(valid_rows)} invoices.")
        except sqlite3.IntegrityError as e:
            messagebox.showerror("Import Failed (Duplicate Invoice #)", f"Import aborted—no rows saved:\n{e}")

    def on_row_select(self, _event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.selected_invoice_id = values[0]

        self.inv_num_entry.delete(0, tk.END)
        self.inv_num_entry.insert(0, values[1])
        self.partner_combo.set(values[2])
        self.issue_entry.delete(0, tk.END)
        self.issue_entry.insert(0, values[3])
        self.due_entry.delete(0, tk.END)
        self.due_entry.insert(0, values[4])
        self.status_combo.set(values[5])

    def clear_form(self):
        self.selected_invoice_id = None
        self.inv_num_entry.delete(0, tk.END)
        self.inv_num_entry.insert(0, self._generate_next_invoice_number())

        if self.partner_combo["values"]:
            self.partner_combo.current(0)

        today = datetime.now()
        self.issue_entry.delete(0, tk.END)
        self.issue_entry.insert(0, today.strftime("%Y-%m-%d"))
        self.due_entry.delete(0, tk.END)
        self.due_entry.insert(0, (today + timedelta(days=14)).strftime("%Y-%m-%d"))
        self.status_combo.set("Draft")
        self.tree.selection_remove(self.tree.selection())
