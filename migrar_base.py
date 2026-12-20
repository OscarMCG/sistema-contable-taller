
from pathlib import Path
import os
import sqlite3

# Base de datos original del proyecto
BASE_DIR = Path(__file__).resolve().parent
ORIGEN = BASE_DIR / "data" / "contabilidad_taller.db"

# Nueva ubicación permanente
DESTINO_DIR = (
    Path(os.environ["LOCALAPPDATA"])
    / "SistemaContableTaller"
    / "data"
)

DESTINO = DESTINO_DIR / "contabilidad_taller.db"

if not ORIGEN.exists():
    raise FileNotFoundError(
        f"No se encontró la base original: {ORIGEN}"
    )

if DESTINO.exists():
    raise FileExistsError(
        f"Ya existe una base de datos en: {DESTINO}. "
        "No se reemplazará para proteger tus datos."
    )

DESTINO_DIR.mkdir(parents=True, exist_ok=True)

# Copiar la base de datos mediante SQLite
with sqlite3.connect(ORIGEN) as origen:
    with sqlite3.connect(DESTINO) as destino:
        origen.backup(destino)

        resultado = destino.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if resultado != "ok":
            destino.close()
            DESTINO.unlink(missing_ok=True)
            raise RuntimeError(
                f"Error de integridad: {resultado}"
            )

        cuentas = destino.execute(
            "SELECT COUNT(*) FROM accounts"
        ).fetchone()[0]

        comprobantes = destino.execute(
            "SELECT COUNT(*) FROM vouchers"
        ).fetchone()[0]

        movimientos = destino.execute(
            "SELECT COUNT(*) FROM journal_lines"
        ).fetchone()[0]

print("Migración completada correctamente.")
print(f"Cuentas: {cuentas}")
print(f"Comprobantes: {comprobantes}")
print(f"Movimientos: {movimientos}")
print(f"Destino: {DESTINO}")
