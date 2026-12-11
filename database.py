"""
database.py - shared database layer for the Invoicing Software project.

EVERYONE in the team imports from this file. Do not create your own tables
somewhere else - if you need a new function, add it here so we all use the same one.

Tables:
    partners       (customers we send invoices to)
    products       (things we sell)
    invoices       -> partner_id references partners(id)
    invoice_items  -> invoice_id references invoices(id)
                   -> product_id references products(id)
"""

import sqlite3
from pathlib import Path

DB_NAME = Path(__file__).resolve().parent / "invoicing.db"


# --------------------------------------------------------------------------
# Connection + table creation
# --------------------------------------------------------------------------

def create_connection(db_file=DB_NAME):
    """Open the database. Foreign keys are OFF by default in SQLite,
    so we switch them on every time we connect."""
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn):
    sql_partners = """ CREATE TABLE IF NOT EXISTS partners (
                            id integer PRIMARY KEY,
                            name text NOT NULL,
                            email text NOT NULL,
                            phone text,
                            address text NOT NULL,
                            tax_number text NOT NULL UNIQUE
                        ); """

    sql_products = """ CREATE TABLE IF NOT EXISTS products (
                            id integer PRIMARY KEY,
                            name text NOT NULL,
                            sku text NOT NULL UNIQUE,
                            unit_price real NOT NULL CHECK (unit_price >= 0),
                            tax_rate real NOT NULL DEFAULT 27,
                            stock integer NOT NULL DEFAULT 0
                        ); """

    # status: Draft, Issued, Paid or Overdue
    sql_invoices = """ CREATE TABLE IF NOT EXISTS invoices (
                            id integer PRIMARY KEY,
                            invoice_number text NOT NULL UNIQUE,
                            partner_id integer NOT NULL,
                            issue_date text NOT NULL,
                            due_date text NOT NULL,
                            status text NOT NULL DEFAULT 'Draft',
                            grand_total real NOT NULL DEFAULT 0,
                            FOREIGN KEY (partner_id) REFERENCES partners (id)
                        ); """

    # ON DELETE CASCADE: deleting an invoice also deletes its items
    sql_invoice_items = """ CREATE TABLE IF NOT EXISTS invoice_items (
                            id integer PRIMARY KEY,
                            invoice_id integer NOT NULL,
                            product_id integer NOT NULL,
                            quantity integer NOT NULL CHECK (quantity > 0),
                            unit_price real NOT NULL,
                            FOREIGN KEY (invoice_id) REFERENCES invoices (id) ON DELETE CASCADE,
                            FOREIGN KEY (product_id) REFERENCES products (id)
                        ); """

    c = conn.cursor()
    c.execute(sql_partners)
    c.execute(sql_products)
    c.execute(sql_invoices)
    c.execute(sql_invoice_items)
    conn.commit()


# --------------------------------------------------------------------------
# Generic helpers
# --------------------------------------------------------------------------

def select_all(conn, table):
    """Return all rows of a table as a list of tuples."""
    allowed = ("partners", "products", "invoices", "invoice_items")
    if table not in allowed:
        raise ValueError("Unknown table: " + table)
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {table}")
    return cur.fetchall()


def count_rows(conn, table):
    return len(select_all(conn, table))


# --------------------------------------------------------------------------
# PARTNERS
# --------------------------------------------------------------------------

PARTNER_COLUMNS = ["name", "email", "phone", "address", "tax_number"]


def insert_partner(conn, partner):
    """partner = (name, email, phone, address, tax_number)"""
    sql = ''' INSERT INTO partners(name,email,phone,address,tax_number)
              VALUES(?,?,?,?,?) '''
    cur = conn.cursor()
    cur.execute(sql, partner)
    conn.commit()
    return cur.lastrowid


def update_partner(conn, partner):
    """partner = (name, email, phone, address, tax_number, id)"""
    sql = ''' UPDATE partners
              SET name = ?, email = ?, phone = ?, address = ?, tax_number = ?
              WHERE id = ?'''
    cur = conn.cursor()
    cur.execute(sql, partner)
    conn.commit()


def delete_partner(conn, id):
    """Raises sqlite3.IntegrityError if the partner still has invoices."""
    sql = 'DELETE FROM partners WHERE id=?'
    cur = conn.cursor()
    cur.execute(sql, (id,))
    conn.commit()


# --------------------------------------------------------------------------
# PRODUCTS
# --------------------------------------------------------------------------

PRODUCT_COLUMNS = ["name", "sku", "unit_price", "tax_rate", "stock"]


def insert_product(conn, product):
    """product = (name, sku, unit_price, tax_rate, stock)"""
    sql = ''' INSERT INTO products(name,sku,unit_price,tax_rate,stock)
              VALUES(?,?,?,?,?) '''
    cur = conn.cursor()
    cur.execute(sql, product)
    conn.commit()
    return cur.lastrowid


def update_product(conn, product):
    """product = (name, sku, unit_price, tax_rate, stock, id)"""
    sql = ''' UPDATE products
              SET name = ?, sku = ?, unit_price = ?, tax_rate = ?, stock = ?
              WHERE id = ?'''
    cur = conn.cursor()
    cur.execute(sql, product)
    conn.commit()


def delete_product(conn, id):
    """Raises sqlite3.IntegrityError if the product is used on an invoice."""
    cur = conn.cursor()
    cur.execute('DELETE FROM products WHERE id=?', (id,))
    conn.commit()


# --------------------------------------------------------------------------
# INVOICES
# --------------------------------------------------------------------------

INVOICE_COLUMNS = ["invoice_number", "partner_id", "issue_date", "due_date", "status"]
INVOICE_STATUSES = ["Draft", "Issued", "Paid", "Overdue"]


def insert_invoice(conn, invoice):
    """invoice = (invoice_number, partner_id, issue_date, due_date, status)
    grand_total starts at 0 and is calculated from the items."""
    sql = ''' INSERT INTO invoices(invoice_number,partner_id,issue_date,due_date,status)
              VALUES(?,?,?,?,?) '''
    cur = conn.cursor()
    cur.execute(sql, invoice)
    conn.commit()
    return cur.lastrowid


def update_invoice(conn, invoice):
    """invoice = (invoice_number, partner_id, issue_date, due_date, status, id)"""
    sql = ''' UPDATE invoices
              SET invoice_number = ?, partner_id = ?, issue_date = ?, due_date = ?, status = ?
              WHERE id = ?'''
    cur = conn.cursor()
    cur.execute(sql, invoice)
    conn.commit()


def delete_invoice(conn, id):
    """Its invoice_items are deleted automatically (ON DELETE CASCADE)."""
    cur = conn.cursor()
    cur.execute('DELETE FROM invoices WHERE id=?', (id,))
    conn.commit()


def select_invoices_by_partner(conn, partner_id):
    cur = conn.cursor()
    """Returns (id, invoice_number, issue_date, due_date, status, grand_total)"""
    cur.execute("""SELECT id, invoice_number, issue_date, due_date, status, grand_total
                   FROM invoices WHERE partner_id = ?""", (partner_id,))
    return cur.fetchall()


def update_invoice_total(conn, invoice_id):
    """Recalculate grand_total = SUM(quantity * unit_price) of the items.
    Call this every time an invoice item is added, edited or deleted."""
    sql = ''' UPDATE invoices
              SET grand_total = (SELECT IFNULL(SUM(quantity * unit_price), 0)
                                 FROM invoice_items
                                 WHERE invoice_id = ?)
              WHERE id = ?'''
    cur = conn.cursor()
    cur.execute(sql, (invoice_id, invoice_id))
    conn.commit()


# --------------------------------------------------------------------------
# INVOICE ITEMS
# --------------------------------------------------------------------------

INVOICE_ITEM_COLUMNS = ["invoice_id", "product_id", "quantity", "unit_price"]


def insert_invoice_item(conn, item):
    """item = (invoice_id, product_id, quantity, unit_price)"""
    sql = ''' INSERT INTO invoice_items(invoice_id,product_id,quantity,unit_price)
              VALUES(?,?,?,?) '''
    cur = conn.cursor()
    cur.execute(sql, item)
    conn.commit()
    update_invoice_total(conn, item[0])
    return cur.lastrowid


def update_invoice_item(conn, item):
    """item = (invoice_id, product_id, quantity, unit_price, id)"""
    cur = conn.cursor()
    cur.execute("SELECT invoice_id FROM invoice_items WHERE id = ?", (item[4],))
    old = cur.fetchone()
    sql = ''' UPDATE invoice_items
              SET invoice_id = ?, product_id = ?, quantity = ?, unit_price = ?
              WHERE id = ?'''
    cur.execute(sql, item)
    conn.commit()
    update_invoice_total(conn, item[0])
    if old and old[0] != item[0]:          # item moved to another invoice
        update_invoice_total(conn, old[0])


def delete_invoice_item(conn, id):
    cur = conn.cursor()
    cur.execute("SELECT invoice_id FROM invoice_items WHERE id = ?", (id,))
    row = cur.fetchone()
    cur.execute('DELETE FROM invoice_items WHERE id=?', (id,))
    conn.commit()
    if row:
        update_invoice_total(conn, row[0])


def select_items_by_invoice(conn, invoice_id):
    """Items of one invoice, with the product name joined in.
    Returns (item_id, product_id, product_name, quantity, unit_price, line_total)"""
    sql = """SELECT invoice_items.id, products.id, products.name,
                    invoice_items.quantity, invoice_items.unit_price,
                    invoice_items.quantity * invoice_items.unit_price
             FROM invoice_items
             INNER JOIN products ON products.id = invoice_items.product_id
             WHERE invoice_items.invoice_id = ?"""
    cur = conn.cursor()
    cur.execute(sql, (invoice_id,))
    return cur.fetchall()


def select_product(conn, product_id):
    cur = conn.cursor()
    """Returns (id, name, sku, unit_price, tax_rate, stock) or None"""
    cur.execute("SELECT id, name, sku, unit_price, tax_rate, stock FROM products WHERE id = ?",
                (product_id,))
    return cur.fetchone()


# --------------------------------------------------------------------------
# Sample data (only inserted when the database is empty)
# --------------------------------------------------------------------------

def insert_sample_data(conn):
    if count_rows(conn, "partners") > 0:
        return

    partners = [
        ("Abc Kft.", "info@abc.hu", "+36 30 123 4567", "Debrecen, Piac u. 10.", "12345678-2-09"),
        ("Tisza Trade Zrt.", "office@tiszatrade.hu", "+36 20 555 1212", "Szeged, Kossuth tér 3.", "23456789-2-06"),
        ("Danube Logistics Kft.", "contact@danubelog.hu", "+36 1 444 7788", "Budapest, Váci út 55.", "34567890-2-41"),
        ("Hortobágy Foods Bt.", "sales@hfoods.hu", "+36 52 333 222", "Hajdúszoboszló, Fő u. 7.", "45678901-1-09"),
        ("Balaton Tech Kft.", "hello@balatontech.hu", "+36 70 999 0001", "Siófok, Petőfi u. 21.", "56789012-2-14"),
    ]
    # (name, sku, unit_price, tax_rate, stock)
    products = [
        ("Laptop", "LAP-001", 289990, 27, 12),
        ("Monitor 27\"", "MON-027", 89990, 27, 20),
        ("Wireless mouse", "MOU-010", 7990, 27, 80),
        ("Keyboard", "KEY-020", 14990, 27, 45),
        ("IT consulting (hour)", "SRV-CONS", 18000, 27, 0),
        ("Software licence (1 year)", "LIC-001", 45000, 27, 100),
        ("USB-C cable", "CAB-USBC", 2990, 27, 150),
        ("Printer paper A4", "PAP-A4", 2490, 27, 300),
        ("Office chair", "CHR-001", 59990, 27, 8),
        ("Website maintenance (month)", "SRV-WEB", 25000, 27, 0),
    ]
    for p in partners:
        insert_partner(conn, p)
    for p in products:
        insert_product(conn, p)

    # (invoice_number, partner_id, issue_date, due_date, status)
    invoices = [
        ("INV-2026-0001", 1, "2026-09-03", "2026-09-18", "Paid"),
        ("INV-2026-0002", 2, "2026-09-15", "2026-09-30", "Paid"),
        ("INV-2026-0003", 1, "2026-10-02", "2026-10-17", "Paid"),
        ("INV-2026-0004", 3, "2026-10-10", "2026-10-25", "Overdue"),
        ("INV-2026-0005", 4, "2026-10-21", "2026-11-05", "Paid"),
        ("INV-2026-0006", 5, "2026-11-04", "2026-11-19", "Issued"),
        ("INV-2026-0007", 2, "2026-11-12", "2026-11-27", "Draft"),
    ]
    for inv in invoices:
        insert_invoice(conn, inv)

    # (invoice_id, product_id, quantity) - unit_price copied from the product
    items = [
        (1, 1, 2), (1, 3, 2), (1, 7, 4),
        (2, 5, 10), (2, 6, 3),
        (3, 2, 2), (3, 4, 2),
        (4, 10, 6), (4, 5, 4),
        (5, 8, 20), (5, 9, 3),
        (6, 1, 5), (6, 2, 5), (6, 3, 5),
        (7, 6, 10), (7, 7, 15),
    ]
    for invoice_id, product_id, qty in items:
        price = select_product(conn, product_id)[3]
        insert_invoice_item(conn, (invoice_id, product_id, qty, price))


def init_database(db_file=DB_NAME):
    """Call this once when the app starts. Returns an open connection."""
    conn = create_connection(db_file)
    create_tables(conn)
    insert_sample_data(conn)
    return conn


if __name__ == "__main__":
    # Run "python database.py" to create the database and print the tables
    conn = init_database()
    for table in ("partners", "products", "invoices", "invoice_items"):
        print(f"\n--- {table} ---")
        for row in select_all(conn, table):
            print(row)
    conn.close()
