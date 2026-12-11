import sqlite3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
from part2_utils import ForeignRecordsWindow, export_query_to_excel

DB_NAME = "invoicing.db"

class ProductsWindow(tk.Toplevel):
    def __init__(self, parent=None, db_path=DB_NAME):
        super().__init__(parent)
        self.db_path = db_path
        self.title("Products Management")
        self.geometry("860x540")
        self.selected_product_id = None

        self._build_ui()
        self.load_products()

    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _build_ui(self):
        top_bar = tk.Frame(self, padx=10, pady=8)
        top_bar.pack(fill="x")

        tk.Label(top_bar, text="Search (Name / SKU):").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.load_products())
        tk.Entry(top_bar, textvariable=self.search_var, width=26).pack(side="left", padx=8)

        tk.Button(top_bar, text="Export Excel", command=self.export_excel).pack(side="right", padx=4)
        tk.Button(top_bar, text="Import Excel", command=self.import_excel).pack(side="right", padx=4)

        form_frame = tk.LabelFrame(self, text="Product Details", padx=10, pady=10)
        form_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(form_frame, text="Product Name:*").grid(row=0, column=0, sticky="w", padx=5, pady=4)
        self.name_entry = tk.Entry(form_frame, width=28)
        self.name_entry.grid(row=0, column=1, padx=5, pady=4)

        tk.Label(form_frame, text="SKU / Code:*").grid(row=0, column=2, sticky="w", padx=5, pady=4)
        self.sku_entry = tk.Entry(form_frame, width=20)
        self.sku_entry.grid(row=0, column=3, padx=5, pady=4)

        tk.Label(form_frame, text="Unit Price (Ft):*").grid(row=1, column=0, sticky="w", padx=5, pady=4)
        self.price_entry = tk.Entry(form_frame, width=28)
        self.price_entry.grid(row=1, column=1, padx=5, pady=4)

        tk.Label(form_frame, text="Tax Rate (%):*").grid(row=1, column=2, sticky="w", padx=5, pady=4)
        self.tax_entry = tk.Entry(form_frame, width=20)
        self.tax_entry.insert(0, "27.0")
        self.tax_entry.grid(row=1, column=3, padx=5, pady=4)

        tk.Label(form_frame, text="Stock Qty:*").grid(row=2, column=0, sticky="w", padx=5, pady=4)
        self.stock_entry = tk.Entry(form_frame, width=28)
        self.stock_entry.insert(0, "0")
        self.stock_entry.grid(row=2, column=1, padx=5, pady=4)

        btn_frame = tk.Frame(self, padx=10, pady=4)
        btn_frame.pack(fill="x")

        tk.Button(btn_frame, text="Add Product", width=12, command=self.add_product).pack(side="left", padx=3)
        tk.Button(btn_frame, text="Update", width=10, command=self.update_product).pack(side="left", padx=3)
        tk.Button(btn_frame, text="Delete", width=10, command=self.delete_product).pack(side="left", padx=3)
        tk.Button(btn_frame, text="Clear", width=8, command=self.clear_form).pack(side="left", padx=3)

        tk.Button(
            btn_frame,
            text="Show Linked Invoice Items",
            font=("Arial", 9, "bold"),
            command=self.show_linked_items
        ).pack(side="right", padx=3)

        table_frame = tk.Frame(self, padx=10, pady=5)
        table_frame.pack(fill="both", expand=True)

        cols = ("id", "name", "sku", "unit_price", "tax_rate", "stock")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings")

        headers = {
            "id": ("ID", 50),
            "name": ("Product Name", 250),
            "sku": ("SKU", 130),
            "unit_price": ("Unit Price", 110),
            "tax_rate": ("Tax (%)", 90),
            "stock": ("Stock", 90),
        }
        for col, (text, width) in headers.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor="center" if col != "name" else "w")

        sb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)

    def _validate_inputs(self):
        name = self.name_entry.get().strip()
        sku = self.sku_entry.get().strip()
        if not name or not sku:
            messagebox.showwarning("Validation Error", "Product Name and SKU are required.")
            return None

        try:
            price = float(self.price_entry.get().strip())
            tax = float(self.tax_entry.get().strip())
            stock = int(self.stock_entry.get().strip())
            if price < 0 or tax < 0 or stock < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Validation Error", "Price and Tax must be positive numbers; Stock must be a whole number.")
            return None
        return name, sku, price, tax, stock

    def load_products(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        query = f"%{self.search_var.get().strip()}%"
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT id, name, sku, unit_price, tax_rate, stock
                FROM products
                WHERE name LIKE ? OR sku LIKE ?
                ORDER BY id DESC
                """,
                (query, query)
            )
            for row in cur.fetchall():
                self.tree.insert("", "end", values=(
                    row[0], row[1], row[2], f"{row[3]:.2f}", f"{row[4]:.1f}%", row[5]
                ))

    def add_product(self):
        data = self._validate_inputs()
        if not data:
            return
        try:
            with self._get_conn() as conn:
                conn.execute(
                    "INSERT INTO products (name, sku, unit_price, tax_rate, stock) VALUES (?, ?, ?, ?, ?)",
                    data
                )
            self.clear_form()
            self.load_products()
        except sqlite3.IntegrityError:
            messagebox.showerror("Database Error", "A product with this SKU already exists.")

    def update_product(self):
        if not self.selected_product_id:
            messagebox.showinfo("Selection Needed", "Select a product first.")
            return
        data = self._validate_inputs()
        if not data:
            return
        try:
            with self._get_conn() as conn:
                conn.execute(
                    "UPDATE products SET name=?, sku=?, unit_price=?, tax_rate=?, stock=? WHERE id=?",
                    (*data, self.selected_product_id)
                )
            self.clear_form()
            self.load_products()
        except sqlite3.IntegrityError:
            messagebox.showerror("Database Error", "SKU must be unique.")

    def delete_product(self):
        if not self.selected_product_id:
            messagebox.showinfo("Selection Needed", "Select a product to delete.")
            return
        if not messagebox.askyesno("Confirm Delete", "Delete selected product?"):
            return
        try:
            with self._get_conn() as conn:
                conn.execute("DELETE FROM products WHERE id=?", (self.selected_product_id,))
            self.clear_form()
            self.load_products()
        except sqlite3.IntegrityError:
            messagebox.showerror("Cannot Delete", "This product is referenced in existing invoice items.")

    def show_linked_items(self):
        if not self.selected_product_id:
            messagebox.showinfo("Selection Needed", "Select a product to view its invoice items.")
            return

        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT ii.id, i.invoice_number, p.name AS partner, ii.quantity, ii.unit_price,
                       ROUND(ii.quantity * ii.unit_price, 2) AS line_total
                FROM invoice_items ii
                JOIN invoices i ON ii.invoice_id = i.id
                JOIN partners p ON i.partner_id = p.id
                WHERE ii.product_id = ?
                """,
                (self.selected_product_id,)
            )
            rows = cur.fetchall()

        ForeignRecordsWindow(
            self,
            f"Invoice Items for Product ID #{self.selected_product_id}",
            ("item_id", "invoice_number", "partner", "quantity", "unit_price", "line_total"),
            rows
        )

    def export_excel(self):
        export_query_to_excel(
            self.db_path,
            "SELECT name, sku, unit_price, tax_rate, stock FROM products ORDER BY id",
            ["name", "sku", "unit_price", "tax_rate", "stock"],
            "products_export.xlsx"
        )

    def import_excel(self):
        path = filedialog.askopenfilename(filetypes=[("Excel Files", "*.xlsx *.xls")])
        if not path:
            return

        required_cols = ["name", "sku", "unit_price", "tax_rate", "stock"]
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
        valid_rows = []

        for idx, row in df.iterrows():
            row_num = idx + 2
            name = "" if pd.isna(row["name"]) else str(row["name"]).strip()
            sku = "" if pd.isna(row["sku"]) else str(row["sku"]).strip()

            if not name or not sku:
                messagebox.showerror("Import Validation Failed", f"Row {row_num}: 'name' and 'sku' are mandatory.")
                return

            try:
                price = float(row["unit_price"])
                tax = float(row["tax_rate"])
                stock = int(row["stock"])
                if price < 0 or tax < 0 or stock < 0:
                    raise ValueError
            except (ValueError, TypeError):
                messagebox.showerror("Import Validation Failed", f"Row {row_num}: Invalid numeric values for price, tax_rate, or stock.")
                return

            valid_rows.append((name, sku, price, tax, stock))

        try:
            with self._get_conn() as conn:
                conn.executemany(
                    "INSERT INTO products (name, sku, unit_price, tax_rate, stock) VALUES (?, ?, ?, ?, ?)",
                    valid_rows
                )
            self.load_products()
            messagebox.showinfo("Import Complete", f"Successfully imported {len(valid_rows)} products.")
        except sqlite3.IntegrityError as e:
            messagebox.showerror("Import Failed (Duplicate SKU)", f"Import aborted—no rows saved:\n{e}")

    def on_row_select(self, _event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.selected_product_id = values[0]

        self.name_entry.delete(0, tk.END)
        self.name_entry.insert(0, values[1])
        self.sku_entry.delete(0, tk.END)
        self.sku_entry.insert(0, values[2])
        self.price_entry.delete(0, tk.END)
        self.price_entry.insert(0, values[3])
        self.tax_entry.delete(0, tk.END)
        self.tax_entry.insert(0, values[4].replace("%", ""))
        self.stock_entry.delete(0, tk.END)
        self.stock_entry.insert(0, values[5])

    def clear_form(self):
        self.selected_product_id = None
        self.name_entry.delete(0, tk.END)
        self.sku_entry.delete(0, tk.END)
        self.price_entry.delete(0, tk.END)
        self.tax_entry.delete(0, tk.END)
        self.tax_entry.insert(0, "27.0")
        self.stock_entry.delete(0, tk.END)
        self.stock_entry.insert(0, "0")
        self.tree.selection_remove(self.tree.selection())
