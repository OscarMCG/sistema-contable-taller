
from pathlib import Path
import os
import sqlite3
import sys
import shutil

# Ubicación donde se guardarán los datos del usuario.
if sys.platform == "win32":
    DATA_DIR = (
        Path(os.environ["LOCALAPPDATA"])
        / "SistemaContableTaller"
        / "data"
    )
else:
    DATA_DIR = Path.home() / ".sistema_contable_taller" / "data"

DB_PATH = DATA_DIR / "contabilidad_taller.db"

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS company (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL,
    tax_id TEXT,
    address TEXT,
    phone TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    nature TEXT NOT NULL CHECK (nature IN ('debit', 'credit')),
    category TEXT,
    parent_id INTEGER,
    is_provisional INTEGER NOT NULL DEFAULT 0 CHECK (is_provisional IN (0, 1)),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    notes TEXT,
    FOREIGN KEY (parent_id) REFERENCES accounts(id)
);

CREATE TABLE IF NOT EXISTS third_parties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    document_type TEXT,
    document_number TEXT,
    role TEXT,
    phone TEXT,
    email TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS import_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file TEXT NOT NULL,
    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'review', 'completed')),
    notes TEXT
);

CREATE TABLE IF NOT EXISTS import_rows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL,
    sheet_name TEXT NOT NULL,
    source_row INTEGER NOT NULL,
    raw_data TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'mapped', 'ignored')),
    review_notes TEXT,
    FOREIGN KEY (batch_id) REFERENCES import_batches(id),
    UNIQUE (batch_id, sheet_name, source_row)
);

CREATE TABLE IF NOT EXISTS vouchers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    voucher_number TEXT NOT NULL,
    voucher_type TEXT NOT NULL,
    voucher_date TEXT,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'review', 'posted', 'void')),
    source_batch_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_batch_id) REFERENCES import_batches(id)
);

CREATE TABLE IF NOT EXISTS journal_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    voucher_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    account_id INTEGER NOT NULL,
    description TEXT,
    debit_cop INTEGER NOT NULL DEFAULT 0 CHECK (debit_cop >= 0),
    credit_cop INTEGER NOT NULL DEFAULT 0 CHECK (credit_cop >= 0),
    third_party_id INTEGER,
    source_sheet TEXT,
    source_row INTEGER,
    FOREIGN KEY (voucher_id) REFERENCES vouchers(id) ON DELETE CASCADE,
    FOREIGN KEY (account_id) REFERENCES accounts(id),
    FOREIGN KEY (third_party_id) REFERENCES third_parties(id),
    UNIQUE (voucher_id, line_number),
    CHECK (
        (debit_cop > 0 AND credit_cop = 0) OR
        (credit_cop > 0 AND debit_cop = 0)
    )
);

CREATE TABLE IF NOT EXISTS support_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    voucher_id INTEGER,
    document_type TEXT,
    document_number TEXT,
    third_party_id INTEGER,
    file_path TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'received', 'verified')),
    notes TEXT,
    FOREIGN KEY (voucher_id) REFERENCES vouchers(id),
    FOREIGN KEY (third_party_id) REFERENCES third_parties(id)
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reference TEXT NOT NULL,
    size TEXT,
    description TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS cost_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    item_type TEXT NOT NULL CHECK (item_type IN ('material', 'operation')),
    description TEXT NOT NULL,
    unit TEXT,
    quantity REAL NOT NULL DEFAULT 0,
    unit_cost_cop INTEGER NOT NULL DEFAULT 0 CHECK (unit_cost_cop >= 0),
    supplier_id INTEGER,
    support_id INTEGER,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    FOREIGN KEY (supplier_id) REFERENCES third_parties(id),
    FOREIGN KEY (support_id) REFERENCES support_documents(id)
);

CREATE INDEX IF NOT EXISTS idx_vouchers_date ON vouchers(voucher_date);
CREATE INDEX IF NOT EXISTS idx_journal_lines_account ON journal_lines(account_id);
CREATE INDEX IF NOT EXISTS idx_import_rows_status ON import_rows(status);
"""


def get_connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Si es la primera ejecución, copiar la base incluida
    # con el programa.
    if not DB_PATH.exists():

        if getattr(sys, "frozen", False):
            carpeta_base = Path(sys._MEIPASS)
        else:
            carpeta_base = Path(__file__).resolve().parent

        base_inicial = (
            carpeta_base / "data" / "contabilidad_taller.db"
        )

        if base_inicial.exists():
            shutil.copy2(base_inicial, DB_PATH)

    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    return connection



def initialize_database():
    with get_connection() as connection:
        connection.executescript(SCHEMA)

    print("Base de datos lista:")
    print(DB_PATH)


if __name__ == "__main__":
    initialize_database()
