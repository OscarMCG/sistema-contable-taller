
import sys
from datetime import date

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QDateEdit, QComboBox,
    QTableWidget, QTableWidgetItem, QMessageBox,
    QHeaderView
)
from PySide6.QtCore import Qt, QDate

from database import get_connection


class LibroDiario(QWidget):

    def __init__(self, comprobante_id=None):
        super().__init__()

        self.comprobante_id = comprobante_id

        self.setWindowTitle("Libro Diario")
        self.resize(1100, 700)

        layout = QVBoxLayout(self)

        titulo = QLabel("REGISTRO DE COMPROBANTES")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(titulo)

        # Datos del comprobante
        datos = QHBoxLayout()

        self.numero = QLineEdit()
        self.numero.setPlaceholderText("Ej: CE-001")

        self.fecha = QDateEdit()
        self.fecha.setCalendarPopup(True)
        self.fecha.setDate(QDate.currentDate())
        self.fecha.setDisplayFormat("yyyy-MM-dd")

        self.tipo = QComboBox()
        self.tipo.addItems([
            "CE - Comprobante de egreso",
            "CI - Comprobante de ingreso",
            "NC - Nota contable"
        ])

        datos.addWidget(QLabel("Número:"))
        datos.addWidget(self.numero)
        datos.addWidget(QLabel("Fecha:"))
        datos.addWidget(self.fecha)
        datos.addWidget(QLabel("Tipo:"))
        datos.addWidget(self.tipo)

        layout.addLayout(datos)

        self.descripcion = QLineEdit()
        self.descripcion.setPlaceholderText(
            "Descripción general del comprobante"
        )
        layout.addWidget(self.descripcion)

        # Tabla de movimientos
        self.tabla = QTableWidget(0, 5)
        self.tabla.setHorizontalHeaderLabels([
            "Cuenta", "Descripción", "Débito", "Crédito", "ID cuenta"
        ])

        self.tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tabla.setColumnHidden(4, True)
        layout.addWidget(self.tabla)

        # Botones
        botones = QHBoxLayout()

        agregar = QPushButton("Agregar movimiento")
        agregar.clicked.connect(self.agregar_fila)

        eliminar = QPushButton("Eliminar movimiento")
        eliminar.clicked.connect(self.eliminar_fila)

        guardar = QPushButton("Guardar comprobante")
        guardar.clicked.connect(self.guardar_comprobante)

        botones.addWidget(agregar)
        botones.addWidget(eliminar)
        botones.addWidget(guardar)

        layout.addLayout(botones)

        # Totales
        self.total_debito = QLabel("Total débito: $0")
        self.total_credito = QLabel("Total crédito: $0")
        self.diferencia = QLabel("Diferencia: $0")

        layout.addWidget(self.total_debito)
        layout.addWidget(self.total_credito)
        layout.addWidget(self.diferencia)

        self.tabla.itemChanged.connect(self.calcular_totales)

        self.cargar_cuentas()

        if self.comprobante_id is not None:
            self.cargar_comprobante()
        else:
            self.agregar_fila()
            self.agregar_fila()

    def cargar_cuentas(self):

        with get_connection() as conexion:
            self.cuentas = conexion.execute("""
                SELECT id, code, name
                FROM accounts
                WHERE is_active = 1
                   OR id IN (
                       SELECT account_id
                       FROM journal_lines
                       WHERE voucher_id = ?
                   )
                ORDER BY code
            """, (self.comprobante_id,)).fetchall()

    def cargar_comprobante(self):

        try:
            with get_connection() as conexion:

                comprobante = conexion.execute("""
                    SELECT voucher_number, voucher_type,
                           voucher_date, description, status
                    FROM vouchers
                    WHERE id = ?
                """, (self.comprobante_id,)).fetchone()

                movimientos = conexion.execute("""
                    SELECT account_id, description,
                           debit_cop, credit_cop
                    FROM journal_lines
                    WHERE voucher_id = ?
                    ORDER BY line_number
                """, (self.comprobante_id,)).fetchall()

            if not comprobante:
                QMessageBox.warning(
                    self, "Aviso",
                    "No se encontró el comprobante."
                )
                self.close()
                return

            numero, tipo, fecha, descripcion, estado = comprobante

            if estado != "draft":
                QMessageBox.warning(
                    self, "No permitido",
                    "Solo se pueden editar comprobantes en borrador."
                )
                self.close()
                return

            self.setWindowTitle(f"Editar comprobante {numero}")

            self.numero.setText(numero)
            self.descripcion.setText(descripcion or "")

            fecha_qdate = QDate.fromString(fecha, "yyyy-MM-dd")
            if fecha_qdate.isValid():
                self.fecha.setDate(fecha_qdate)

            indice_tipo = self.tipo.findText(
                tipo, Qt.MatchFlag.MatchStartsWith
            )
            if indice_tipo >= 0:
                self.tipo.setCurrentIndex(indice_tipo)

            self.tabla.setRowCount(0)

            for cuenta_id, concepto, debito, credito in movimientos:

                self.agregar_fila()

                fila = self.tabla.rowCount() - 1
                combo = self.tabla.cellWidget(fila, 0)

                indice_cuenta = combo.findData(cuenta_id)

                if indice_cuenta >= 0:
                    combo.setCurrentIndex(indice_cuenta)

                self.tabla.setItem(
                    fila, 1, QTableWidgetItem(concepto or "")
                )
                self.tabla.setItem(
                    fila, 2, QTableWidgetItem(str(debito))
                )
                self.tabla.setItem(
                    fila, 3, QTableWidgetItem(str(credito))
                )

            self.calcular_totales()

        except Exception as error:
            QMessageBox.critical(
                self, "Error al cargar comprobante", str(error)
            )
            self.close()

    def agregar_fila(self):

        fila = self.tabla.rowCount()
        self.tabla.insertRow(fila)

        combo = QComboBox()
        combo.addItem("Seleccione una cuenta", None)

        for cuenta_id, codigo, nombre in self.cuentas:
            combo.addItem(
                f"{codigo} - {nombre}",
                cuenta_id
            )

        self.tabla.setCellWidget(fila, 0, combo)

        combo.currentIndexChanged.connect(
            lambda _, c=combo: self.actualizar_cuenta(c)
        )

        self.tabla.setItem(fila, 1, QTableWidgetItem(""))
        self.tabla.setItem(fila, 2, QTableWidgetItem("0"))
        self.tabla.setItem(fila, 3, QTableWidgetItem("0"))

    def actualizar_cuenta(self, combo):

        for fila in range(self.tabla.rowCount()):
            if self.tabla.cellWidget(fila, 0) is combo:

                cuenta_id = combo.currentData()

                self.tabla.setItem(
                    fila,
                    4,
                    QTableWidgetItem(
                        str(cuenta_id) if cuenta_id else ""
                    )
                )
                break

    def eliminar_fila(self):

        fila = self.tabla.currentRow()

        if fila >= 0:
            self.tabla.removeRow(fila)
            self.calcular_totales()

    def obtener_valor(self, fila, columna):

        item = self.tabla.item(fila, columna)

        if item is None:
            return 0

        texto = item.text().strip()

        if not texto:
            return 0

        return int(texto)

    def calcular_totales(self):

        debito = 0
        credito = 0

        for fila in range(self.tabla.rowCount()):

            try:
                debito += self.obtener_valor(fila, 2)
                credito += self.obtener_valor(fila, 3)
            except ValueError:
                continue

        diferencia = debito - credito

        self.total_debito.setText(
            f"Total débito: ${debito:,.0f}"
        )

        self.total_credito.setText(
            f"Total crédito: ${credito:,.0f}"
        )

        self.diferencia.setText(
            f"Diferencia: ${diferencia:,.0f}"
        )

    def guardar_comprobante(self):

        numero = self.numero.text().strip()
        descripcion = self.descripcion.text().strip()

        if not numero:
            QMessageBox.warning(
                self, "Validación",
                "Debes ingresar el número del comprobante."
            )
            return

        movimientos = []
        total_debito = 0
        total_credito = 0

        for fila in range(self.tabla.rowCount()):

            combo = self.tabla.cellWidget(fila, 0)

            if combo is None:
                continue

            cuenta_id = combo.currentData()

            item_concepto = self.tabla.item(fila, 1)
            concepto = (
                item_concepto.text().strip()
                if item_concepto else ""
            )

            try:
                debito = self.obtener_valor(fila, 2)
                credito = self.obtener_valor(fila, 3)
            except ValueError:
                QMessageBox.warning(
                    self, "Error",
                    f"Valor inválido en la fila {fila + 1}."
                )
                return

            if cuenta_id is None:
                QMessageBox.warning(
                    self, "Validación",
                    f"Selecciona una cuenta en la fila {fila + 1}."
                )
                return

            if debito < 0 or credito < 0:
                QMessageBox.warning(
                    self, "Validación",
                    "No se permiten valores negativos."
                )
                return

            if (debito > 0 and credito > 0) or (
                debito == 0 and credito == 0
            ):
                QMessageBox.warning(
                    self, "Validación",
                    f"La fila {fila + 1} debe tener débito o crédito, pero no ambos."
                )
                return

            movimientos.append((
                cuenta_id, concepto, debito, credito
            ))

            total_debito += debito
            total_credito += credito

        if len(movimientos) < 2:
            QMessageBox.warning(
                self, "Validación",
                "El comprobante necesita al menos dos movimientos."
            )
            return

        if total_debito != total_credito:
            QMessageBox.warning(
                self, "Comprobante descuadrado",
                "Los débitos y créditos deben ser iguales."
            )
            return

        fecha = self.fecha.date().toString("yyyy-MM-dd")
        tipo = self.tipo.currentText().split(" - ")[0]

        try:
            with get_connection() as conexion:

                if self.comprobante_id is None:

                    cursor = conexion.execute("""
                        INSERT INTO vouchers (
                            voucher_number,
                            voucher_type,
                            voucher_date,
                            description,
                            status
                        )
                        VALUES (?, ?, ?, ?, 'draft')
                    """, (
                        numero,
                        tipo,
                        fecha,
                        descripcion
                    ))

                    voucher_id = cursor.lastrowid

                else:

                    cursor = conexion.execute("""
                        UPDATE vouchers
                        SET voucher_number = ?,
                            voucher_type = ?,
                            voucher_date = ?,
                            description = ?
                        WHERE id = ? AND status = 'draft'
                    """, (
                        numero,
                        tipo,
                        fecha,
                        descripcion,
                        self.comprobante_id
                    ))

                    if cursor.rowcount != 1:
                        raise ValueError(
                            "El comprobante ya no existe o dejó de ser un borrador."
                        )

                    voucher_id = self.comprobante_id

                    conexion.execute("""
                        DELETE FROM journal_lines
                        WHERE voucher_id = ?
                    """, (voucher_id,))

                for numero_linea, movimiento in enumerate(
                    movimientos, start=1
                ):

                    cuenta_id, concepto, debito, credito = movimiento

                    conexion.execute("""
                        INSERT INTO journal_lines (
                            voucher_id,
                            line_number,
                            account_id,
                            description,
                            debit_cop,
                            credit_cop
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        voucher_id,
                        numero_linea,
                        cuenta_id,
                        concepto,
                        debito,
                        credito
                    ))

            if self.comprobante_id is None:

                QMessageBox.information(
                    self, "Correcto",
                    "Comprobante guardado como borrador."
                )

                self.numero.clear()
                self.descripcion.clear()
                self.tabla.setRowCount(0)
                self.agregar_fila()
                self.agregar_fila()
                self.calcular_totales()

            else:

                QMessageBox.information(
                    self, "Correcto",
                    "Comprobante actualizado correctamente."
                )
                self.close()

        except Exception as error:

            QMessageBox.critical(
                self, "Error al guardar",
                str(error)
            )
