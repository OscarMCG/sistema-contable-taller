
from pathlib import Path
from openpyxl import load_workbook

from database import get_connection


BASE_DIR = Path(__file__).resolve().parent
EXCEL_PATH = BASE_DIR / "Contabilidad_Taller_Calzado_2026.xlsx"

HOJA = "Plan de cuentas"


def leer_cuentas():

    if not EXCEL_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {EXCEL_PATH}"
        )

    libro = load_workbook(
        EXCEL_PATH,
        data_only=True,
        read_only=True
    )

    if HOJA not in libro.sheetnames:
        raise ValueError(f"No existe la hoja: {HOJA}")

    hoja = libro[HOJA]

    encabezados = [
        celda.value for celda in hoja[4]
    ]

    esperados = [
        "Código sugerido",
        "Cuenta",
        "Naturaleza",
        "Clasificación",
        "Observación"
    ]

    if encabezados[:5] != esperados:
        raise ValueError(
            "Las columnas del Excel no coinciden "
            "con la estructura esperada."
        )

    cuentas = []

    for fila in hoja.iter_rows(min_row=5, values_only=True):

        codigo, nombre, naturaleza, categoria, observacion = fila[:5]

        if not codigo or not nombre:
            continue

        codigo = str(codigo).strip()
        nombre = str(nombre).strip()
        naturaleza = str(naturaleza).strip().lower()

        if naturaleza == "débito":
            naturaleza_db = "debit"

        elif naturaleza == "crédito":
            naturaleza_db = "credit"

        else:
            raise ValueError(
                f"Naturaleza no reconocida en cuenta {codigo}"
            )

        categoria = str(categoria or "").strip()
        observacion = str(observacion or "").strip()

        provisional = int(
            "provisional" in categoria.lower()
            or "provisional" in observacion.lower()
            or "xxxx" in codigo.lower()
        )

        cuentas.append({
            "code": codigo,
            "name": nombre,
            "nature": naturaleza_db,
            "category": categoria,
            "notes": observacion,
            "provisional": provisional
        })

    libro.close()

    return cuentas


def revisar_importacion(cuentas):

    with get_connection() as connection:

        existentes = {
            fila[0]
            for fila in connection.execute(
                "SELECT code FROM accounts"
            ).fetchall()
        }

    nuevas = []
    duplicadas = []

    for cuenta in cuentas:

        if cuenta["code"] in existentes:
            duplicadas.append(cuenta)
        else:
            nuevas.append(cuenta)

    print("\n========== RESUMEN DE IMPORTACIÓN ==========")

    print(f"Cuentas encontradas en Excel: {len(cuentas)}")
    print(f"Cuentas nuevas: {len(nuevas)}")
    print(f"Cuentas ya existentes: {len(duplicadas)}")

    print("\nCUENTAS NUEVAS:")

    for cuenta in nuevas:
        print(
            f'{cuenta["code"]} - {cuenta["name"]} '
            f'| {cuenta["category"]}'
        )

    print("\nCUENTAS QUE NO SE DUPLICARÁN:")

    for cuenta in duplicadas:
        print(
            f'{cuenta["code"]} - {cuenta["name"]}'
        )

    return nuevas


def importar():

    cuentas = leer_cuentas()

    nuevas = revisar_importacion(cuentas)

    if not nuevas:
        print("\nNo hay cuentas nuevas para importar.")
        return

    respuesta = input(
        "\n¿Deseas guardar las cuentas nuevas? (S/N): "
    ).strip().lower()

    if respuesta != "s":
        print("\nImportación cancelada. No se modificó la base.")
        return

    with get_connection() as connection:

        for cuenta in nuevas:

            connection.execute("""
                INSERT INTO accounts (
                    code,
                    name,
                    nature,
                    category,
                    is_provisional,
                    notes
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                cuenta["code"],
                cuenta["name"],
                cuenta["nature"],
                cuenta["category"],
                cuenta["provisional"],
                cuenta["notes"]
            ))

    print(
        f"\nImportación terminada: {len(nuevas)} cuentas guardadas."
    )


if __name__ == "__main__":

    try:
        importar()

    except Exception as error:
        print(f"\nERROR: {error}")

