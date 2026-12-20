
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QDialog, QHBoxLayout
)
from PySide6.QtCore import Qt

from database import get_connection
from journal import LibroDiario


class DetalleComprobante(QDialog):

    def __init__(self, comprobante_id, parent=None):
        super().__init__(parent)

        self.comprobante_id = comprobante_id

        self.setWindowTitle("Detalle del comprobante")
        self.resize(950, 500)

        layout = QVBoxLayout(self)

        self.titulo = QLabel("DETALLE DEL COMPROBANTE")
        self.titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.titulo)

        self.tabla = QTableWidget(0, 5)
        self.tabla.setHorizontalHeaderLabels([
            "Cuenta", "Descripción", "Débito", "Crédito", "ID"
        ])

        self.tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tabla.setColumnHidden(4, True)
        layout.addWidget(self.tabla)

        self.lbl_totales = QLabel()
        layout.addWidget(self.lbl_totales)

        boton_cerrar = QPushButton("Cerrar")
        boton_cerrar.clicked.connect(self.close)
        layout.addWidget(boton_cerrar)

        self.cargar_detalle()

    def cargar_detalle(self):

        try:
            with get_connection() as conexion:

                comprobante = conexion.execute("""
                    SELECT voucher_number, voucher_type,
                           voucher_date, description, status
                    FROM vouchers
                    WHERE id = ?
                """, (self.comprobante_id,)).fetchone()

                movimientos = conexion.execute("""
                    SELECT
                        accounts.code,
                        accounts.name,
                        journal_lines.description,
                        journal_lines.debit_cop,
                        journal_lines.credit_cop,
                        journal_lines.id
                    FROM journal_lines
                    INNER JOIN accounts
                        ON accounts.id = journal_lines.account_id
                    WHERE journal_lines.voucher_id = ?
                    ORDER BY journal_lines.line_number
                """, (self.comprobante_id,)).fetchall()

            if not comprobante:
                QMessageBox.warning(
                    self, "Aviso", "No se encontró el comprobante."
                )
                return

            numero, tipo, fecha, descripcion, estado = comprobante

            self.titulo.setText(
                f"COMPROBANTE {numero} | {tipo} | {fecha} | "
                f"Estado: {estado}\n{descripcion or ''}"
            )

            self.tabla.setRowCount(0)

            total_debito = 0
            total_credito = 0

            for movimiento in movimientos:

                codigo, cuenta, descripcion_linea, debito, credito, id_linea = movimiento

                fila = self.tabla.rowCount()
                self.tabla.insertRow(fila)

                valores = [
                    f"{codigo} - {cuenta}",
                    descripcion_linea or "",
                    f"${debito:,.0f}",
                    f"${credito:,.0f}",
                    str(id_linea)
                ]

                for columna, valor in enumerate(valores):
                    item = QTableWidgetItem(valor)
                    item.setFlags(
                        item.flags() & ~Qt.ItemFlag.ItemIsEditable
                    )

                    if columna in (2, 3):
                        item.setTextAlignment(
                            Qt.AlignmentFlag.AlignRight |
                            Qt.AlignmentFlag.AlignVCenter
                        )

                    self.tabla.setItem(fila, columna, item)

                total_debito += debito
                total_credito += credito

            self.lbl_totales.setText(
                f"TOTAL DÉBITO: ${total_debito:,.0f}    "
                f"TOTAL CRÉDITO: ${total_credito:,.0f}    "
                f"DIFERENCIA: ${total_debito - total_credito:,.0f}"
            )

        except Exception as error:
            QMessageBox.critical(self, "Error", str(error))


class ListaComprobantes(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Comprobantes registrados")
        self.resize(1000, 600)

        layout = QVBoxLayout(self)

        titulo = QLabel("CONSULTA DE COMPROBANTES")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(titulo)

        self.tabla = QTableWidget(0, 6)

        self.tabla.setHorizontalHeaderLabels([
            "ID", "Número", "Tipo", "Fecha", "Descripción", "Estado"
        ])

        self.tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tabla.cellDoubleClicked.connect(
            self.abrir_detalle
        )

        layout.addWidget(self.tabla)

        botones = QHBoxLayout()

        boton_editar = QPushButton("Editar borrador")
        boton_editar.clicked.connect(self.editar_comprobante)

        boton_revision = QPushButton("Enviar a revisión")
        boton_revision.clicked.connect(self.enviar_revision)
        boton_contabilizar = QPushButton("Contabilizar")

        boton_contabilizar.clicked.connect(self.contabilizar)

        boton_anular = QPushButton("Anular")
        boton_anular.clicked.connect(self.anular_comprobante)

        boton_actualizar = QPushButton("Actualizar")
        boton_actualizar.clicked.connect(self.cargar_comprobantes)

        botones.addWidget(boton_editar)
        botones.addWidget(boton_revision)
        botones.addWidget(boton_contabilizar)
        botones.addWidget(boton_anular)
        botones.addWidget(boton_actualizar)

        layout.addLayout(botones)

        self.cargar_comprobantes()

    def cargar_comprobantes(self):

        try:
            with get_connection() as conexion:

                comprobantes = conexion.execute("""
                    SELECT id, voucher_number, voucher_type,
                           voucher_date, description, status
                    FROM vouchers
                    ORDER BY id DESC
                """).fetchall()

            self.tabla.setRowCount(0)

            for comprobante in comprobantes:

                fila = self.tabla.rowCount()
                self.tabla.insertRow(fila)

                for columna, valor in enumerate(comprobante):

                    item = QTableWidgetItem(
                        str(valor) if valor is not None else ""
                    )

                    item.setFlags(
                        item.flags() & ~Qt.ItemFlag.ItemIsEditable
                    )

                    self.tabla.setItem(fila, columna, item)

        except Exception as error:
            QMessageBox.critical(self, "Error", str(error))

    def editar_comprobante(self):

        fila = self.tabla.currentRow()

        if fila < 0:
            QMessageBox.warning(
                self, "Aviso",
                "Primero selecciona un comprobante."
            )
            return

        comprobante_id = int(
            self.tabla.item(fila, 0).text()
        )

        estado = self.tabla.item(fila, 5).text()

        if estado != "draft":
            QMessageBox.warning(
                self, "No permitido",
                "Solo puedes editar comprobantes en estado draft."
            )
            return

        self.ventana_edicion = LibroDiario(comprobante_id)
        self.ventana_edicion.show()

    def obtener_comprobante_seleccionado(self):

        fila = self.tabla.currentRow()

        if fila < 0:
            QMessageBox.warning(
                self, "Aviso",
                "Primero selecciona un comprobante."
            )
            return None

        return int(self.tabla.item(fila, 0).text())

    def validar_comprobante(self, conexion, comprobante_id):

        resultado = conexion.execute("""
            SELECT
                COUNT(*),
                COALESCE(SUM(debit_cop), 0),
                COALESCE(SUM(credit_cop), 0)
            FROM journal_lines
            WHERE voucher_id = ?
        """, (comprobante_id,)).fetchone()

        cantidad, debito, credito = resultado

        if cantidad < 2:
            return False, "El comprobante necesita al menos dos movimientos."

        if debito <= 0 or credito <= 0 or debito != credito:
            return False, "Los débitos y créditos no están equilibrados."

        return True, ""

    def enviar_revision(self):

        comprobante_id = self.obtener_comprobante_seleccionado()

        if comprobante_id is None:
            return

        try:
            with get_connection() as conexion:

                estado = conexion.execute("""
                    SELECT status
                    FROM vouchers
                    WHERE id = ?
                """, (comprobante_id,)).fetchone()

                if not estado or estado[0] != "draft":
                    QMessageBox.warning(
                        self, "Aviso",
                        "Solo puedes enviar borradores a revisión."
                    )
                    return

                valido, mensaje = self.validar_comprobante(
                    conexion, comprobante_id
                )

                if not valido:
                    QMessageBox.warning(self, "Validación", mensaje)
                    return

                respuesta = QMessageBox.question(
                    self,
                    "Enviar a revisión",
                    "¿Deseas enviar este comprobante a revisión?"
                )

                if respuesta != QMessageBox.StandardButton.Yes:
                    return

                conexion.execute("""
                    UPDATE vouchers
                    SET status = 'review'
                    WHERE id = ? AND status = 'draft'
                """, (comprobante_id,))

            self.cargar_comprobantes()

            QMessageBox.information(
                self, "Correcto",
                "El comprobante pasó a revisión."
            )

        except Exception as error:
            QMessageBox.critical(self, "Error", str(error))

    def contabilizar(self):

        comprobante_id = self.obtener_comprobante_seleccionado()

        if comprobante_id is None:
            return

        try:
            with get_connection() as conexion:

                estado = conexion.execute("""
                    SELECT status
                    FROM vouchers
                    WHERE id = ?
                """, (comprobante_id,)).fetchone()

                if not estado or estado[0] != "review":
                    QMessageBox.warning(
                        self, "Aviso",
                        "Solo puedes contabilizar comprobantes en revisión."
                    )
                    return

                valido, mensaje = self.validar_comprobante(
                    conexion, comprobante_id
                )

                if not valido:
                    QMessageBox.warning(self, "Validación", mensaje)
                    return

                respuesta = QMessageBox.question(
                    self,
                    "Contabilizar",
                    "¿Confirmas la contabilización? "
                    "Después no podrás editar este comprobante."
                )

                if respuesta != QMessageBox.StandardButton.Yes:
                    return

                conexion.execute("""
                    UPDATE vouchers
                    SET status = 'posted'
                    WHERE id = ? AND status = 'review'
                """, (comprobante_id,))

            self.cargar_comprobantes()

            QMessageBox.information(
                self, "Correcto",
                "El comprobante quedó contabilizado."
            )

        except Exception as error:
            QMessageBox.critical(self, "Error", str(error))

    def anular_comprobante(self):

        comprobante_id = self.obtener_comprobante_seleccionado()

        if comprobante_id is None:
            return

        try:
            with get_connection() as conexion:

                estado = conexion.execute("""
                    SELECT status
                    FROM vouchers
                    WHERE id = ?
                """, (comprobante_id,)).fetchone()

                if not estado or estado[0] not in ("draft", "review"):
                    QMessageBox.warning(
                        self, "Aviso",
                        "Solo puedes anular borradores o comprobantes en revisión."
                    )
                    return

                respuesta = QMessageBox.question(
                    self,
                    "Anular comprobante",
                    "¿Estás seguro de anular este comprobante? "
                    "Sus movimientos se conservarán."
                )

                if respuesta != QMessageBox.StandardButton.Yes:
                    return

                conexion.execute("""
                    UPDATE vouchers
                    SET status = 'void'
                    WHERE id = ? AND status IN ('draft', 'review')
                """, (comprobante_id,))

            self.cargar_comprobantes()

            QMessageBox.information(
                self, "Correcto",
                "El comprobante fue anulado."
            )

        except Exception as error:
            QMessageBox.critical(self, "Error", str(error))

    def abrir_detalle(self, fila, columna):

        item = self.tabla.item(fila, 0)

        if item is None:
            return

        comprobante_id = int(item.text())

        self.ventana_detalle = DetalleComprobante(
            comprobante_id, self
        )

        self.ventana_detalle.exec()
