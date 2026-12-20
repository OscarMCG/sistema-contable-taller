
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem,
    QHeaderView
)
from PySide6.QtCore import Qt
from database import get_connection


class BalancePrueba(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Balance de prueba")
        self.resize(1050, 600)

        layout = QVBoxLayout(self)

        titulo = QLabel("BALANCE DE PRUEBA")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
            padding: 15px;
        """)

        layout.addWidget(titulo)

        self.tabla = QTableWidget()
        self.tabla.setColumnCount(6)

        self.tabla.setHorizontalHeaderLabels([
            "Código",
            "Cuenta",
            "Total débito",
            "Total crédito",
            "Saldo débito",
            "Saldo crédito"
        ])

        self.tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.tabla)

        self.total_debito = QLabel("Total débito: $0")
        self.total_credito = QLabel("Total crédito: $0")
        self.total_saldo_debito = QLabel("Saldo débito: $0")
        self.total_saldo_credito = QLabel("Saldo crédito: $0")

        layout.addWidget(self.total_debito)
        layout.addWidget(self.total_credito)
        layout.addWidget(self.total_saldo_debito)
        layout.addWidget(self.total_saldo_credito)

        self.cargar_informe()

    def cargar_informe(self):

        conexion = get_connection()
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                a.code,
                a.name,
                COALESCE(m.debito, 0),
                COALESCE(m.credito, 0)
            FROM accounts AS a
            LEFT JOIN (
                SELECT
                    jl.account_id,
                    SUM(jl.debit_cop) AS debito,
                    SUM(jl.credit_cop) AS credito
                FROM journal_lines AS jl
                INNER JOIN vouchers AS v
                    ON jl.voucher_id = v.id
                WHERE v.status = 'posted'
                GROUP BY jl.account_id
            ) AS m
                ON a.id = m.account_id
            WHERE COALESCE(m.debito, 0) > 0
               OR COALESCE(m.credito, 0) > 0
            ORDER BY a.code
        """)

        cuentas = cursor.fetchall()
        conexion.close()

        self.tabla.setRowCount(0)

        total_debito = 0
        total_credito = 0
        total_saldo_debito = 0
        total_saldo_credito = 0

        for cuenta in cuentas:

            codigo, nombre, debito, credito = cuenta

            debito = debito or 0
            credito = credito or 0

            saldo_debito = max(debito - credito, 0)
            saldo_credito = max(credito - debito, 0)

            total_debito += debito
            total_credito += credito
            total_saldo_debito += saldo_debito
            total_saldo_credito += saldo_credito

            fila = self.tabla.rowCount()
            self.tabla.insertRow(fila)

            datos = [
                codigo,
                nombre,
                f"${debito:,.0f}",
                f"${credito:,.0f}",
                f"${saldo_debito:,.0f}",
                f"${saldo_credito:,.0f}"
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

        self.total_saldo_debito.setText(
            f"Total saldo débito: ${total_saldo_debito:,.0f}"
        )

        self.total_saldo_credito.setText(
            f"Total saldo crédito: ${total_saldo_credito:,.0f}"
        )
