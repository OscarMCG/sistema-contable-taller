
from pathlib import Path
from openpyxl import load_workbook

BASE_DIR = Path(__file__).resolve().parent
EXCEL_PATH = BASE_DIR / "Contabilidad_Taller_Calzado_2026.xlsx"

libro = load_workbook(EXCEL_PATH, data_only=True, read_only=True)
hoja = libro["Libro Diario"]

rangos = [
    (18, 30),
    (115, 125),
    (145, 164)
]

for inicio, fin in rangos:
    print(f"\n========== FILAS {inicio} A {fin} ==========")

    for numero in range(inicio, fin + 1):
        valores = [
            hoja.cell(numero, columna).value
            for columna in range(1, 8)
        ]

        if any(valor is not None for valor in valores):
            print(f"FILA {numero}: {valores}")

libro.close()
