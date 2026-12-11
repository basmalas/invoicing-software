"""Part 3: Invoice items management window."""

import sqlite3
import math
import pandas as pd
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import database as db
from common import show_product


class InvoiceItemsWindow(tk.Toplevel):
    """Manage the line items belonging to an invoice.

    Compatible with main.py: InvoiceItemsWindow(parent, conn)
    Also supports InvoicesWindow callback: InvoiceItemsWindow(
        parent, conn, invoice_id, on_close_callback=callback
    )
    """

    def __init__(self, parent, conn, invoice_id=None, on_close_callback=None):
        super().__init__(parent)
        self.conn = conn
        self.invoice_id = int(invoice_id) if invoice_id is not None else None
        self.selected_item_id = None
        self.on_close_callback = on_close_callback
        self.invoice_map = {}  # displayed invoice number -> database ID
        self.product_map = {}  # displayed product -> database ID

        self.title("Invoice Items Management")
        self.geometry("1080x600")
        self.protocol("WM_DELETE_WINDOW", self.close_window)

        self._build_ui()
        self.load_dropdowns()
        self.load_items()

    def _build_ui(self):
        # Select which invoice's items to manage.
        invoice_frame = tk.LabelFrame(self, text="Invoice", padx=10, pady=8)
        invoice_frame.pack(fill="x", padx=10, pady=8)

        tk.Label(invoice_frame, text="Invoice number:").pack(side="left")
        self.invoice_combo = ttk.Combobox(invoice_frame, state="readonly", width=28)
        self.invoice_combo.pack(side="left", padx=8)
        self.invoice_combo.bind("<<ComboboxSelected>>", self.on_invoice_change)

        # Item input fields.
        form = tk.LabelFrame(self, text="Invoice Item Details", padx=10, pady=10)
        form.pack(fill="x", padx=10, pady=5)

        tk.Label(form, text="Product:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.product_combo = ttk.Combobox(form, state="readonly", width=30)
        self.product_combo.grid(row=0, column=1, padx=5, pady=5)
        self.product_combo.bind("<<ComboboxSelected>>", self.on_product_change)

        tk.Label(form, text="Quantity:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        self.quantity_entry = tk.Entry(form, width=14)
        self.quantity_entry.grid(row=0, column=3, padx=5, pady=5)

        tk.Label(form, text="Unit price:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.price_entry = tk.Entry(form, width=18)
        self.price_entry.grid(row=1, column=1, sticky="w", padx=5, pady=5)

        button_frame = tk.Frame(form)
        button_frame.grid(row=1, column=2, columnspan=2, padx=5, pady=5, sticky="e")
        tk.Button(button_frame, text="Add Item", command=self.add_item).pack(side="left", padx=3)
        tk.Button(button_frame, text="Update Item", command=self.update_item).pack(side="left", padx=3)
        tk.Button(button_frame, text="Delete Item", command=self.delete_item).pack(side="left", padx=3)
        tk.Button(button_frame, text="Clear", command=self.clear_form).pack(side="left", padx=3)

        excel_frame = tk.Frame(self)
        excel_frame.pack(fill="x", padx=10, pady=5)
        tk.Button(excel_frame, text="Import Excel", command=self.import_excel).pack(side="left", padx=3)
        tk.Button(excel_frame, text="Export Excel", command=self.export_excel).pack(side="left", padx=3)

        # Items table.
        table_frame = tk.Frame(self, padx=10, pady=5)
        table_frame.pack(fill="both", expand=True)

        columns = ("id", "product_id", "product", "quantity", "unit_price", "line_total", "action")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        headings = {
            "id": ("Item ID", 70),
            "product_id": ("Product ID", 80),
            "product": ("Product", 260),
            "quantity": ("Quantity", 100),
            "unit_price": ("Unit Price (Ft)", 130),
            "line_total": ("Subtotal (Ft)", 140),
            "action": ("Action", 130),
        }
        for col, (heading, width) in headings.items():
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor="center")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)
        self.tree.bind("<ButtonRelease-1>", self.on_action_click)
        self.tree.bind("<Return>", self.show_selected_product)

        self.total_label = tk.Label(self, text="Invoice total: 0 Ft", font=("Arial", 12, "bold"))
        self.total_label.pack(anchor="e", padx=20, pady=8)

    def load_dropdowns(self):
        invoices = self.conn.execute(
            "SELECT id, invoice_number FROM invoices ORDER BY id DESC"
        ).fetchall()
        products = self.conn.execute(
            "SELECT id, name, sku, unit_price FROM products ORDER BY name"
        ).fetchall()

        self.invoice_map = {number: int(inv_id) for inv_id, number in invoices}
        self.invoice_combo["values"] = list(self.invoice_map.keys())

        self.product_map = {
            f"{name} ({sku})": int(product_id)
            for product_id, name, sku, _price in products
        }
        self.product_combo["values"] = list(self.product_map.keys())

        # If opened from an invoice, select that invoice automatically.
        if self.invoice_id is not None:
            for number, inv_id in self.invoice_map.items():
                if inv_id == self.invoice_id:
                    self.invoice_combo.set(number)
                    break
        elif self.invoice_combo["values"]:
            self.invoice_combo.current(0)
            self.invoice_id = self.invoice_map[self.invoice_combo.get()]

    def on_invoice_change(self, _event=None):
        number = self.invoice_combo.get()
        self.invoice_id = self.invoice_map.get(number)
        self.clear_form()
        self.load_items()

    def on_product_change(self, _event=None):
        product_label = self.product_combo.get()
        product_id = self.product_map.get(product_label)
        if product_id is None:
            return
        product = db.select_product(self.conn, product_id)
        if product:
            self.price_entry.delete(0, tk.END)
            self.price_entry.insert(0, str(product[3]))

    def load_items(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        if self.invoice_id is None:
            self.total_label.config(text="Invoice total: 0 Ft")
            return

        rows = db.select_items_by_invoice(self.conn, self.invoice_id)
        for item_id, product_id, product_name, quantity, unit_price, line_total in rows:
            self.tree.insert("", "end", values=(
                item_id, product_id, product_name, quantity,
                f"{unit_price:,.2f}", f"{line_total:,.2f}", "View Product"
            ))

        total = self.conn.execute(
            "SELECT grand_total FROM invoices WHERE id = ?", (self.invoice_id,)
        ).fetchone()
        amount = total[0] if total else 0
        self.total_label.config(text=f"Invoice total: {amount:,.2f} Ft")

    def validate_inputs(self):
        if self.invoice_id is None:
            messagebox.showwarning("Validation", "Please select an invoice.", parent=self)
            return None

        product_label = self.product_combo.get()
        product_id = self.product_map.get(product_label)
        if product_id is None:
            messagebox.showwarning("Validation", "Please select a product.", parent=self)
            return None

        quantity_text = self.quantity_entry.get().strip()
        price_text = self.price_entry.get().strip()
        try:
            quantity = int(quantity_text)
            price = float(price_text)
            if quantity <= 0 or price < 0 or not math.isfinite(price):
                raise ValueError
        except (ValueError, TypeError):
            messagebox.showwarning(
                "Validation",
                "Quantity must be a positive whole number and unit price must be a non-negative number.",
                parent=self,
            )
            return None

        return int(self.invoice_id), int(product_id), quantity, price

    def add_item(self):
        data = self.validate_inputs()
        if data is None:
            return
        try:
            db.insert_invoice_item(self.conn, data)
            self.clear_form()
            self.load_items()
        except sqlite3.IntegrityError as exc:
            messagebox.showerror("Database Error", f"Could not add item:\n{exc}", parent=self)

    def update_item(self):
        if self.selected_item_id is None:
            messagebox.showinfo("Selection Needed", "Select an item to update.", parent=self)
            return
        data = self.validate_inputs()
        if data is None:
            return
        try:
            db.update_invoice_item(self.conn, (*data, int(self.selected_item_id)))
            self.clear_form()
            self.load_items()
        except sqlite3.IntegrityError as exc:
            messagebox.showerror("Database Error", f"Could not update item:\n{exc}", parent=self)

    def delete_item(self):
        if self.selected_item_id is None:
            messagebox.showinfo("Selection Needed", "Select an item to delete.", parent=self)
            return
        if not messagebox.askyesno("Confirm Delete", "Delete the selected invoice item?", parent=self):
            return
        try:
            db.delete_invoice_item(self.conn, int(self.selected_item_id))
            self.clear_form()
            self.load_items()
        except sqlite3.IntegrityError as exc:
            messagebox.showerror("Database Error", f"Could not delete item:\n{exc}", parent=self)

    def on_row_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        self.selected_item_id = int(values[0])

        # Find the displayed product label for this product ID.
        for label, product_id in self.product_map.items():
            if product_id == int(values[1]):
                self.product_combo.set(label)
                break

        self.quantity_entry.delete(0, tk.END)
        self.quantity_entry.insert(0, str(values[3]))
        self.price_entry.delete(0, tk.END)
        self.price_entry.insert(0, str(values[4]).replace(",", ""))

    def clear_form(self):
        self.selected_item_id = None
        self.product_combo.set("")
        self.quantity_entry.delete(0, tk.END)
        self.price_entry.delete(0, tk.END)
        self.tree.selection_remove(self.tree.selection())

    def close_window(self):
        if self.on_close_callback:
            try:
                self.on_close_callback()
            except Exception:
                pass
        self.destroy()

    def export_excel(self):
        if self.invoice_id is None:
            messagebox.showwarning("Validation", "Select an invoice first.", parent=self)
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")])
        if not path:
            return
        try:
            df = pd.read_sql_query("SELECT product_id, quantity, unit_price FROM invoice_items WHERE invoice_id = ?", self.conn, params=(self.invoice_id,))
            df.to_excel(path, index=False)
            messagebox.showinfo("Export", "Excel file saved.", parent=self)
        except Exception as exc:
            messagebox.showerror("Export error", str(exc), parent=self)

    def import_excel(self):
        if self.invoice_id is None:
            messagebox.showwarning("Validation", "Select an invoice first.", parent=self)
            return
        path = filedialog.askopenfilename(parent=self, filetypes=[("Excel files", "*.xlsx")])
        if not path:
            return
        try:
            df = pd.read_excel(path)
            columns = ["product_id", "quantity", "unit_price"]
            if len(df.columns) != 3 or set(df.columns) != set(columns):
                raise ValueError("Required columns: product_id, quantity, unit_price")
            if df.empty:
                raise ValueError("The file contains no items.")
            items = []
            for row_number, row in enumerate(df[columns].itertuples(index=False, name=None), start=2):
                try:
                    if any(isinstance(v, bool) for v in row):
                        raise ValueError("Boolean values are not allowed.")
                    product, quantity, price = map(float, row)
                    if not all(math.isfinite(v) for v in (product, quantity, price)):
                        raise ValueError("Missing or invalid number.")
                    if not product.is_integer() or not quantity.is_integer() or quantity <= 0 or price < 0:
                        raise ValueError("Invalid product ID, quantity or price.")
                    if not db.select_product(self.conn, int(product)):
                        raise ValueError("Product does not exist.")
                    items.append((self.invoice_id, int(product), int(quantity), price))
                except (ValueError, TypeError, OverflowError) as exc:
                    raise ValueError(f"Excel row {row_number}: {exc}") from exc
            if not messagebox.askyesno("Confirm import", f"Add {len(items)} items to {self.invoice_combo.get()}? Existing items will remain.", parent=self):
                return
            with self.conn:
                self.conn.executemany("INSERT INTO invoice_items (invoice_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)", items)
                self.conn.execute("UPDATE invoices SET grand_total = (SELECT COALESCE(SUM(quantity * unit_price), 0) FROM invoice_items WHERE invoice_id = ?) WHERE id = ?", (self.invoice_id, self.invoice_id))
            self.clear_form()
            self.load_items()
            messagebox.showinfo("Import", f"Imported {len(items)} items.", parent=self)
        except Exception as exc:
            messagebox.showerror("Import error", str(exc), parent=self)

    def on_action_click(self, event):
        # Treeview cells are not widgets; treat the Action cell as a row action.
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        if self.tree.identify_column(event.x) != "#7":
            return
        row = self.tree.identify_row(event.y)
        if row:
            values = self.tree.item(row, "values")
            show_product(self, self.conn, int(values[1]))

    def show_selected_product(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an invoice item first.", parent=self)
            return
        values = self.tree.item(selection[0], "values")
        show_product(self, self.conn, int(values[1]))
