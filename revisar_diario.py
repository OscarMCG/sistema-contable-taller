
from pathlib import Path
from openpyxl import load_workbook

BASE_DIR = Path(__file__).resolve().parent
EXCEL_PATH = BASE_DIR / "Contabilidad_Taller_Calzado_2026.xlsx"

libro = load_workbook(
    EXCEL_PATH,
    data_only=True,
    read_only=True
)

hoja = libro["Libro Diario"]

print("\n========== ESTRUCTURA DEL LIBRO DIARIO ==========\n")

for numero_fila, fila in enumerate(
    hoja.iter_rows(min_row=1, max_row=15, values_only=True),
    start=1
):
    datos = [
        f"{columna}: {valor}"
        for columna, valor in enumerate(fila, start=1)
        if valor is not None
    ]

    print(f"FILA {numero_fila}:")
    print(" | ".join(datos))
    print("-" * 60)

libro.close()
