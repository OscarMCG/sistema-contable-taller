from accounts import PlanCuentas
from journal import LibroDiario
from journal_list import ListaComprobantes
from ledger import LibroMayor
from reports import BalancePrueba
import sys
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton
)
from PySide6.QtCore import Qt


class VentanaPrincipal(QMainWindow):
    def abrir_lista_comprobantes(self):
        self.ventana_comprobantes = ListaComprobantes()
        self.ventana_comprobantes.show()

    def abrir_libro_diario(self):
        self.ventana_diario = LibroDiario()
        self.ventana_diario.show()

    def abrir_plan_cuentas(self):
        self.ventana_cuentas = PlanCuentas()
        self.ventana_cuentas.show()
    def abrir_libro_mayor(self):
        self.ventana_mayor = LibroMayor()
        self.ventana_mayor.show()
    def abrir_informes(self):
        self.ventana_informes = BalancePrueba()
        self.ventana_informes.show()

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Sistema Contable - Taller de Calzado")
        self.resize(1000, 650)

        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)

        titulo = QLabel("SISTEMA CONTABLE")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("""
            font-size: 28px;
            font-weight: bold;
            color: #1f3a5f;
            padding: 20px;
        """)

        subtitulo = QLabel("Administración del taller de calzado")
        subtitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        boton_diario = QPushButton("Libro diario")
        boton_mayor = QPushButton("Libro mayor")
        boton_cuentas = QPushButton("Plan de cuentas")
        boton_informes = QPushButton("Informes contables")
        boton_consulta = QPushButton("Consultar comprobantes")

        boton_consulta.clicked.connect(self.abrir_lista_comprobantes)
        boton_cuentas.clicked.connect(self.abrir_plan_cuentas)
        boton_diario.clicked.connect(self.abrir_libro_diario)
        boton_mayor.clicked.connect(self.abrir_libro_mayor)
        boton_informes.clicked.connect(self.abrir_informes)

        layout.addWidget(titulo)
        layout.addWidget(subtitulo)
        layout.addSpacing(30)
        layout.addWidget(boton_diario)
        layout.addWidget(boton_mayor)
        layout.addWidget(boton_cuentas)
        layout.addWidget(boton_informes)
        layout.addWidget(boton_consulta)
        layout.addStretch()
        

        self.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                padding: 14px;
                background-color: #e8eef5;
                border-radius: 6px;
            }

            QPushButton:hover {
                background-color: #cbd9e8;
            }
        """)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    ventana = VentanaPrincipal()
    ventana.show()

    sys.exit(app.exec())
