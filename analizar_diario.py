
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

total_filas = 0
sin_fecha = 0
sin_comprobante = 0
sin_cuenta = 0
sin_debito_credito = 0
con_dos_valores = 0

total_debitos = 0
total_creditos = 0

print("\n========== DIAGNÓSTICO DEL LIBRO DIARIO ==========\n")

for numero, fila in enumerate(
    hoja.iter_rows(min_row=5, values_only=True),
    start=5
):
    fecha, comprobante, codigo, descripcion, debito, credito, soporte = fila[:7]

    if not any(valor is not None for valor in fila[:7]):
        continue

    total_filas += 1

    if fecha is None:
        sin_fecha += 1

    if comprobante is None:
        sin_comprobante += 1

    if codigo is None:
        sin_cuenta += 1

    debito = debito or 0
    credito = credito or 0

    total_debitos += debito
    total_creditos += credito

    if debito == 0 and credito == 0:
        sin_debito_credito += 1

    if debito > 0 and credito > 0:
        con_dos_valores += 1

    if codigo is None or (
        debito == 0 and credito == 0
    ) or (
        debito > 0 and credito > 0
    ):
        print(f"REVISAR FILA {numero}:")
        print(f"  Fecha: {fecha}")
        print(f"  Comprobante: {comprobante}")
        print(f"  Cuenta: {codigo}")
        print(f"  Descripción: {descripcion}")
        print(f"  Débito: {debito}")
        print(f"  Crédito: {credito}")
        print()

print("\n========== RESUMEN ==========")
print(f"Filas con información: {total_filas}")
print(f"Filas sin fecha: {sin_fecha}")
print(f"Filas sin comprobante: {sin_comprobante}")
print(f"Filas sin código de cuenta: {sin_cuenta}")
print(f"Filas sin débito ni crédito: {sin_debito_credito}")
print(f"Filas con débito y crédito simultáneos: {con_dos_valores}")
print(f"Total débitos: ${total_debitos:,.0f}")
print(f"Total créditos: ${total_creditos:,.0f}")
print(f"Diferencia: ${total_debitos - total_creditos:,.0f}")

libro.close()

