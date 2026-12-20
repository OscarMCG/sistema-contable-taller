
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt
from database import get_connection


class LibroMayor(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Libro Mayor")
        self.resize(950, 550)

        layout = QVBoxLayout(self)

        titulo = QLabel("LIBRO MAYOR")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(titulo)

        layout.addWidget(QLabel("Seleccionar cuenta:"))

        self.cuenta = QComboBox()
        self.cuenta.currentIndexChanged.connect(
            self.cargar_movimientos
        )
        layout.addWidget(self.cuenta)

        self.tabla = QTableWidget()
        self.tabla.setColumnCount(7)
        self.tabla.setHorizontalHeaderLabels([
            "Fecha",
            "Comprobante",
            "Tipo",
            "Descripción",
            "Débito",
            "Crédito",
            "Saldo neto"
        ])

        self.tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.tabla)

        self.total_debito = QLabel("Total débito: $0")
        self.total_credito = QLabel("Total crédito: $0")
        self.saldo = QLabel("Saldo neto: $0")

        layout.addWidget(self.total_debito)
        layout.addWidget(self.total_credito)
        layout.addWidget(self.saldo)

        self.cargar_cuentas()

    def cargar_cuentas(self):

        conexion = get_connection()
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT id, code, name
            FROM accounts
            ORDER BY code
        """)

        cuentas = cursor.fetchall()
        conexion.close()

        self.cuenta.clear()

        for cuenta in cuentas:
            self.cuenta.addItem(
                f"{cuenta[1]} - {cuenta[2]}",
                cuenta[0]
            )

    def cargar_movimientos(self):

        cuenta_id = self.cuenta.currentData()

        if cuenta_id is None:
            return

        conexion = get_connection()
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                v.voucher_date,
                v.voucher_number,
                v.voucher_type,
                jl.description,
                jl.debit_cop,
                jl.credit_cop
            FROM journal_lines AS jl
            INNER JOIN vouchers AS v
                ON jl.voucher_id = v.id
            WHERE jl.account_id = ?
              AND v.status = 'posted'
            ORDER BY v.voucher_date, v.id, jl.line_number
        """, (cuenta_id,))

        movimientos = cursor.fetchall()
        conexion.close()

        self.tabla.setRowCount(0)

        total_debito = 0
        total_credito = 0
        saldo = 0

        for movimiento in movimientos:

            fecha, numero, tipo, descripcion, debito, credito = movimiento

            debito = debito or 0
            credito = credito or 0

            total_debito += debito
            total_credito += credito
            saldo += debito - credito

            fila = self.tabla.rowCount()
            self.tabla.insertRow(fila)

            datos = [
                fecha,
                numero,
                tipo,
                descripcion,
                f"${debito:,.0f}",
                f"${credito:,.0f}",
                f"${saldo:,.0f}"
            ]

            for columna, dato in enumerate(datos):
                item = QTableWidgetItem(str(dato))
                self.tabla.setItem(fila, columna, item)

        self.total_debito.setText(
            f"Total débito: ${total_debito:,.0f}"
        )

        self.total_credito.setText(
            f"Total crédito: ${total_credito:,.0f}"
        )

        self.saldo.setText(
            f"Saldo neto (débito - crédito): ${saldo:,.0f}"
        )
