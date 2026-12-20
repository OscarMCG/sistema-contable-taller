
from pathlib import Path
from openpyxl import load_workbook

BASE_DIR = Path(__file__).resolve().parent
EXCEL_PATH = BASE_DIR / "Contabilidad_Taller_Calzado_2026.xlsx"

libro = load_workbook(EXCEL_PATH, data_only=False)
hoja = libro["Libro Diario"]

filas = [25, 26, 27, 28, 29, 30, 119, 120, 121, 122, 145, 146]

for numero in filas:
    print(f"\n========== FILA {numero} ==========")

    for columna in range(1, 8):
        celda = hoja.cell(numero, columna)

        print(
            f"{celda.coordinate}: "
            f"valor={celda.value!r} | "
            f"tipo={celda.data_type} | "
            f"formato={celda.number_format}"
        )

libro.close()
