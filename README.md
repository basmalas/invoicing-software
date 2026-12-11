[README_invoicing-software.md](https://github.com/user-attachments/files/36238762/README_invoicing-software.md)
# Invoicing Software (Python, Tkinter, SQLite)

A desktop invoicing application that manages business partners, products and invoices, and creates sales reports with charts. Built as a university group project for the **Developing Data Handling** course at the University of Debrecen. **Grade: 5 (top grade).**

## Team

| Member | Part |
|---|---|
| Basmala Soliman | Shared database layer, main window, Partners window, shared helpers and theme |
| Jana Saleh | Products and Invoices windows |
| Zain Abu Ragheb | Invoice Items window and Reports |

## Features

- **SQLite database** with four related tables: partners, products, invoices and invoice items
- **Foreign keys enforced** (`PRAGMA foreign_keys = ON`): deleting an invoice removes its items, and partners or products used on an invoice cannot be deleted
- **Automatic totals**: an invoice's total is recalculated whenever one of its items changes
- **Full CRUD** in every window: add, edit, delete and list rows
- **Excel import and export** for each table (pandas + openpyxl)
- **Related-row windows**: open an invoice's items, or the partner and product behind a row, with one click
- **Input validation** when typing data and when importing files
- **Three reports** built with pandas and matplotlib, with the charts shown inside the app window
- **Consistent colour theme** across all windows

## Database Design

```
partners 1 ──── * invoices 1 ──── * invoice_items * ──── 1 products
```

- An invoice belongs to one partner
- An invoice has many items
- Each item refers to one product

## Code Structure

| File | Purpose |
|---|---|
| `main.py` | Main window with the menu; opens every other window |
| `database.py` | Creates the tables and holds all SQL functions, shared by every window |
| `validation.py` | Shared input checks |
| `common.py` | Shared table widget and related-row windows |
| `theme.py` | Colours and styles for all windows |
| `partners_window.py` and the other window files | One window per table, plus the reports window |

## Tech Stack

| Tool | Purpose |
|---|---|
| Python 3 | Core language |
| Tkinter | Windows, forms, buttons and tables |
| SQLite | Single-file relational database |
| pandas + openpyxl | Reports and Excel import/export |
| matplotlib | Charts embedded in the app |

## How to Run

```bash
git clone https://github.com/basmalas/invoicing-software.git
cd invoicing-software
pip install pandas matplotlib openpyxl
python main.py
```

The database file is created automatically the first time the app runs.

## Screenshots

<!-- Add screenshots of the main window, an invoice window and a report here -->

## Key Learnings

- Designing a normalised relational database with foreign keys and cascading deletes
- Building a multi-window desktop application with a shared code base
- Combining three developers' work into one application through a shared database layer
- Validating user input and imported data
- Turning database queries into reports and charts with pandas and matplotlib

## Author

**Basmala Soliman**
- GitHub: [github.com/basmalas](https://github.com/basmalas)
- LinkedIn: [linkedin.com/in/basmalaraafatt](https://linkedin.com/in/basmalaraafatt)
