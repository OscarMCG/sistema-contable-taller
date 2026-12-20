
import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QComboBox,
    QCheckBox, QTableWidget, QTableWidgetItem,
    QMessageBox, QHeaderView
)

from database import get_connection


class PlanCuentas(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Plan de cuentas")
        self.resize(1000, 650)

        self.account_id = None

        layout = QVBoxLayout(self)

        titulo = QLabel("PLAN DE CUENTAS")
        titulo.setStyleSheet(
            "font-size: 22px; font-weight: bold; padding: 10px;"
        )
        layout.addWidget(titulo)

        # Formulario
        formulario = QFormLayout()

        self.codigo = QLineEdit()
        self.codigo.setPlaceholderText("Ejemplo: 1105")

        self.nombre = QLineEdit()
        self.nombre.setPlaceholderText("Nombre de la cuenta")

        self.naturaleza = QComboBox()
        self.naturaleza.addItem("Débito", "debit")
        self.naturaleza.addItem("Crédito", "credit")

        self.categoria = QLineEdit()
        self.categoria.setPlaceholderText("Ejemplo: Activo")

        self.cuenta_padre = QComboBox()

        self.notas = QLineEdit()

        self.provisional = QCheckBox("Cuenta provisional")
        self.activa = QCheckBox("Cuenta activa")
        self.activa.setChecked(True)

        formulario.addRow("Código:", self.codigo)
        formulario.addRow("Nombre:", self.nombre)
        formulario.addRow("Naturaleza:", self.naturaleza)
        formulario.addRow("Categoría:", self.categoria)
        formulario.addRow("Cuenta superior:", self.cuenta_padre)
        formulario.addRow("Notas:", self.notas)
        formulario.addRow("", self.provisional)
        formulario.addRow("", self.activa)

        layout.addLayout(formulario)

        # Botones
        botones = QHBoxLayout()

        self.btn_guardar = QPushButton("Guardar cuenta")
        self.btn_nueva = QPushButton("Nueva cuenta")
        self.btn_actualizar = QPushButton("Actualizar lista")

        botones.addWidget(self.btn_guardar)
        botones.addWidget(self.btn_nueva)
        botones.addWidget(self.btn_actualizar)

        layout.addLayout(botones)

        # Tabla
        self.tabla = QTableWidget()
        self.tabla.setColumnCount(6)

        self.tabla.setHorizontalHeaderLabels([
            "Código",
            "Nombre",
            "Naturaleza",
            "Categoría",
            "Cuenta superior",
            "Estado"
        ])

        self.tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tabla.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.tabla.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        layout.addWidget(self.tabla)

        # Conectar botones
        self.btn_guardar.clicked.connect(self.guardar_cuenta)
        self.btn_nueva.clicked.connect(self.limpiar_formulario)
        self.btn_actualizar.clicked.connect(self.cargar_cuentas)

        self.tabla.itemSelectionChanged.connect(
            self.seleccionar_cuenta
        )

        self.cargar_cuentas()

    def cargar_padres(self, excluir_id=None):

        self.cuenta_padre.clear()
        self.cuenta_padre.addItem("(Sin cuenta superior)", None)

        try:
            with get_connection() as connection:

                if excluir_id is not None:

                    # Buscar las subcuentas para evitar ciclos.
                    resultado = connection.execute("""
                        WITH RECURSIVE descendants(id) AS (
                            SELECT id FROM accounts WHERE parent_id = ?
                            UNION ALL
                            SELECT a.id
                            FROM accounts a
                            JOIN descendants d ON a.parent_id = d.id
                        )
                        SELECT id FROM descendants
                    """, (excluir_id,)).fetchall()

                    excluidos = {excluir_id}
                    excluidos.update(fila[0] for fila in resultado)

                else:
                    excluidos = set()

                cuentas = connection.execute("""
                    SELECT id, code, name
                    FROM accounts
                    WHERE is_active = 1
                    ORDER BY code
                """).fetchall()

                for account_id, code, name in cuentas:

                    if account_id not in excluidos:
                        self.cuenta_padre.addItem(
                            f"{code} - {name}",
                            account_id
                        )

        except sqlite3.Error as error:
            QMessageBox.critical(self, "Error", str(error))

    def cargar_cuentas(self):

        try:
            with get_connection() as connection:

                cuentas = connection.execute("""
                    SELECT
                        a.id,
                        a.code,
                        a.name,
                        a.nature,
                        a.category,
                        a.is_provisional,
                        a.is_active,
                        p.code,
                        p.name
                    FROM accounts a
                    LEFT JOIN accounts p ON a.parent_id = p.id
                    ORDER BY a.code
                """).fetchall()

            self.tabla.setRowCount(0)

            for cuenta in cuentas:

                (
                    account_id, code, name, nature,
                    category, provisional, active,
                    parent_code, parent_name
                ) = cuenta

                fila = self.tabla.rowCount()
                self.tabla.insertRow(fila)

                naturaleza = (
                    "Débito" if nature == "debit" else "Crédito"
                )

                padre = (
                    f"{parent_code} - {parent_name}"
                    if parent_code else "-"
                )

                estado = "Activa" if active else "Inactiva"

                valores = [
                    code, name, naturaleza,
                    category or "", padre, estado
                ]

                for columna, valor in enumerate(valores):

                    item = QTableWidgetItem(str(valor))

                    if columna == 0:
                        item.setData(
                            Qt.ItemDataRole.UserRole,
                            account_id
                        )

                    self.tabla.setItem(fila, columna, item)

            self.cargar_padres(self.account_id)

        except sqlite3.Error as error:
            QMessageBox.critical(self, "Error", str(error))

    def seleccionar_cuenta(self):

        fila = self.tabla.currentRow()

        if fila < 0:
            return

        item = self.tabla.item(fila, 0)

        self.account_id = item.data(Qt.ItemDataRole.UserRole)

        try:
            with get_connection() as connection:

                cuenta = connection.execute("""
                    SELECT code, name, nature, category,
                           parent_id, notes, is_provisional, is_active
                    FROM accounts
                    WHERE id = ?
                """, (self.account_id,)).fetchone()

            if cuenta is None:
                return

            (
                code, name, nature, category,
                parent_id, notes, provisional, active
            ) = cuenta

            self.codigo.setText(code)
            self.nombre.setText(name)

            indice = self.naturaleza.findData(nature)
            self.naturaleza.setCurrentIndex(indice)

            self.categoria.setText(category or "")
            self.notas.setText(notes or "")
            self.provisional.setChecked(bool(provisional))
            self.activa.setChecked(bool(active))

            self.cargar_padres(self.account_id)

            indice_padre = self.cuenta_padre.findData(parent_id)
            self.cuenta_padre.setCurrentIndex(
                indice_padre if indice_padre >= 0 else 0
            )

            self.btn_guardar.setText("Actualizar cuenta")

        except sqlite3.Error as error:
            QMessageBox.critical(self, "Error", str(error))

    def guardar_cuenta(self):

        codigo = self.codigo.text().strip()
        nombre = self.nombre.text().strip()
        naturaleza = self.naturaleza.currentData()
        categoria = self.categoria.text().strip()
        notas = self.notas.text().strip()

        parent_id = self.cuenta_padre.currentData()

        provisional = int(self.provisional.isChecked())
        activa = int(self.activa.isChecked())

        if not codigo or not nombre:
            QMessageBox.warning(
                self,
                "Datos incompletos",
                "Debes ingresar el código y el nombre."
            )
            return

        try:
            with get_connection() as connection:

                if self.account_id is None:

                    connection.execute("""
                        INSERT INTO accounts (
                            code, name, nature, category,
                            parent_id, is_provisional,
                            is_active, notes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        codigo, nombre, naturaleza, categoria,
                        parent_id, provisional, activa, notas
                    ))

                    mensaje = "Cuenta creada correctamente."

                else:

                    connection.execute("""
                        UPDATE accounts
                        SET code = ?,
                            name = ?,
                            nature = ?,
                            category = ?,
                            parent_id = ?,
                            is_provisional = ?,
                            is_active = ?,
                            notes = ?
                        WHERE id = ?
                    """, (
                        codigo, nombre, naturaleza, categoria,
                        parent_id, provisional, activa, notas,
                        self.account_id
                    ))

                    mensaje = "Cuenta actualizada correctamente."

            QMessageBox.information(self, "Correcto", mensaje)

            self.limpiar_formulario()
            self.cargar_cuentas()

        except sqlite3.IntegrityError as error:
            QMessageBox.warning(
                self,
                "No se pudo guardar",
                f"Revisa el código o la cuenta superior.\n{error}"
            )

        except sqlite3.Error as error:
            QMessageBox.critical(self, "Error", str(error))

    def limpiar_formulario(self):

        self.account_id = None

        self.codigo.clear()
        self.nombre.clear()
        self.categoria.clear()
        self.notas.clear()

        self.naturaleza.setCurrentIndex(0)
        self.provisional.setChecked(False)
        self.activa.setChecked(True)

        self.cargar_padres()
        self.tabla.clearSelection()

        self.btn_guardar.setText("Guardar cuenta")
