# Segundo ensayo, amplitud observada

La retención fija mejoró el promedio en la banda de 25 % y perdió esa ventaja al comprimir el mismo movimiento a la banda de 50 %. Se conocían los resultados de los dos primeros paneles cuando se formuló esta pregunta. Se prueba si medir la amplitud reciente en la propia unidad SPI mejora la transferencia entre escalas.

Cada 256 ticks se cierra un bloque de precio. Su recorrido incluye el cierre del bloque anterior. La amplitud es una media suavizada de esos recorridos y dos referencias de cierres miden tendencia. Se compara ajustar distancias de Ancla con añadir una reserva en tendencia bajista y con participar de una subida confirmada. Se ensayan dos distancias de venta por variante. La selección usa solo las 25 ventanas de desarrollo y exactamente el criterio anterior, con los mismos pesos. La mejor variante queda fijada aunque pierda.

La comprobación principal de esta pregunta es un tercer sorteo de 25 ventanas con semilla 2026112516 que empieza el 19 de enero de 2023. No contiene las sesiones de desarrollo. Puede reutilizar sesiones de A y B, cuya coincidencia se cuantifica. A y B también se publican como sensibilidad. Cada muestra contiene 5 intervalos disjuntos de 52 sesiones y 20.000 ticks por empresa. Los nombres, las fechas de mercado y el índice del tick final son desconocidos para las estrategias.

## Reproducir en VS Code

Desde la raíz de `proyecto-4`, en el entorno Python con NumPy del proyecto, se reproducen las ventanas que ya incluyen su manifiesto verificable. La síntesis y el testbench requieren la cadena iCE40 y Verilator del proyecto. Se ejecutó en macOS.

```sh
python experiments/cosecha/evaluar_cosecha.py desarrollo
python experiments/cosecha/medir_amplitud.py desarrollo
python experiments/cosecha/medir_amplitud.py contraste_c
python experiments/cosecha/verificar.py amplitud_participar_4
```

La terminal muestra la media por mercado y el resumen de la tanda. El programa, la imagen de una estrategia y las ocho verificaciones quedan en `evidence/competition/cosecha/amplitud_participar_4/`. La síntesis usa el RTL y el archivo de pines vigentes. En `medias_mercado.csv` y `resumen_pareado.csv` están las comparaciones de todas las tandas. El comando de verificación termina en la generación de la imagen local.
