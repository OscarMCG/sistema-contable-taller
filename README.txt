SISTEMA CONTABLE - TALLER DE CALZADO

Primer paso: inicializar la base de datos local.

1. Instala Python 3.10 o superior.
2. Abre esta carpeta en Visual Studio Code.
3. Abre Terminal > New Terminal.
4. Ejecuta:

   python database.py

Se creará la carpeta data y el archivo:
   data/contabilidad_taller.db

No se necesita internet ni instalar paquetes externos para este primer paso.

IMPORTANTE:
- La base de datos conserva tablas para cuentas, terceros, comprobantes,
  movimientos contables, soportes, costeo e importación del Excel.
- La importación inicial se hará primero a una zona de revisión para conservar
  las filas originales y no publicar movimientos incompletos o dudosos.
- Los asientos solo se podrán marcar como contabilizados cuando estén revisados
  y sus débitos y créditos estén equilibrados.
