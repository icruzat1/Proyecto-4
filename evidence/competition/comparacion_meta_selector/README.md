# Ancla y Swing: comparación en las prácticas

Prueba solicitada por Ignacio con `tb/practica_meta.csv`. Se incluyen también
corridas de control de la práctica multimercado `tb/practica.csv`, sin sustituir
ese archivo ni cambiar los datos empleados por defecto para la entrega.

Cada prueba empieza con 10.000 de caja, sin acciones. Las órdenes se ejecutan
al siguiente precio y pagan 5 por orden ejecutada. El patrimonio incluye la caja
y las acciones al último precio, después de las comisiones. La caída porcentual
es la mayor caída del patrimonio respecto de un máximo previo.

## Práctica META completa

| Estrategia | Patrimonio | Órdenes | Comisiones | Caída máxima |
|---|---:|---:|---:|---:|
| Ancla, selector SW1 | 10.774 | 14 | 70 | 36,08 % |
| Swing30 v3, selector SW2 | 32.597 | 111 | 555 | 19,78 % |
| Swing30 original, imagen independiente | 32.968 | 108 | 540 | 22,68 % |
| Swing30 v2, imagen independiente | 35.421 | 116 | 580 | 19,42 % |
| No operar | 10.000 | 0 | 0 | 0 % |
| Comprar y mantener del banco | 9.695 | 1 | 5 | 60,41 % |

SW2 sigue seleccionando Swing30 **v3**: ni la versión original ni v2 están
seleccionadas por SW2 en la imagen combinada actual.

El precio pasa de 108 a 184 entre los ticks 17.199 y 17.200. Ancla mantiene
46 acciones en ese cambio y su patrimonio aumenta 3.496 por la variación del
precio. Swing v3 mantiene 163 y aumenta 12.388. Swing v2 mantiene 183 y aumenta
13.908. Ninguna de las tres ejecuta una orden en ese tick. El salto explica
parte de la diferencia final, pero no demuestra que una estrategia predijera
el cambio.

## Práctica multimercado completa

| Estrategia | Patrimonio | Órdenes | Comisiones | Caída máxima |
|---|---:|---:|---:|---:|
| Ancla, selector SW1 | 11.917 | 25 | 125 | 47,53 % |
| Swing30 v3, selector SW2 | 36.339 | 112 | 560 | 24,51 % |
| Swing30 v2, imagen independiente | 33.794 | 104 | 520 | 26,27 % |
| No operar | 10.000 | 0 | 0 | 0 % |
| Comprar y mantener del banco | 6.497 | 1 | 5 | 61,96 % |

La referencia del banco hace una compra inicial virtual; en la práctica
multimercado adquiere 66 acciones, por encima del máximo de 63 por comando SPI.
Es la referencia oficial de esa simulación, no una estrategia SPI causal.

Ambas prácticas son muestras conocidas que ya fueron utilizadas durante el
desarrollo. Los resultados de estas pruebas no garantizan el desempeño en las
series ocultas. El proyecto mantiene separada la prueba solicitada de META de
los datos por defecto para la entrega. El uso de los switches en competencia
debe ser confirmado de acuerdo con las restricciones del curso.

Si se consideran exclusivamente estas dos prácticas, Swing v3 supera a Ancla
en patrimonio y tiene menor caída porcentual en ambas. Bajo ese criterio,
la prueba favorece recomendar Swing v3 como primera opción frente a Ancla.
Swing v2 supera a v3 en META, mientras v3 supera a v2 en la multimercado. Este
ensayo no cambia el firmware ni la decisión anterior registrada en el proyecto.

## Validación y reproducción

Cada simulación siguiente contiene 20.000 precios a 0,1 ms por precio y reloj
de 25 MHz. Todas aprobaron los cinco controles del banco y coinciden tick a tick
con su modelo de referencia en las órdenes calculadas y ejecutadas, la caja,
las acciones y el patrimonio. Las dos corridas META del selector también se
contrastaron con un emulador RV32E de instrucciones. El firmware usado por las
cuatro corridas del selector coincide con el `trade.hex` de la imagen combinada
de prueba. La imagen física y su comunicación con la maestra no se probaron con
estas series.

Desde la raíz del repositorio, con Verilator disponible:

```sh
python3 tools/project.py sim --variant selector --switches 1 --series tb/practica_meta.csv --ticks 20000 --engine verilator --tag comparacion_meta_ancla --archive
python3 tools/project.py sim --variant selector --switches 2 --series tb/practica_meta.csv --ticks 20000 --engine verilator --tag comparacion_meta_swing --archive
python3 tools/project.py sim --variant swing30 --series tb/practica_meta.csv --ticks 20000 --engine verilator --tag comparacion_meta --archive
python3 tools/project.py sim --variant swing30_v2 --series tb/practica_meta.csv --ticks 20000 --engine verilator --tag comparacion_meta --archive
python3 tools/project.py sim --variant selector --switches 1 --series tb/practica.csv --ticks 20000 --engine verilator --tag comparacion_practica_ancla --archive
python3 tools/project.py sim --variant selector --switches 2 --series tb/practica.csv --ticks 20000 --engine verilator --tag comparacion_practica_swing --archive
python3 tools/project.py sim --variant swing30_v2 --series tb/practica.csv --ticks 20000 --engine verilator --tag comparacion_practica --archive
python3 tools/emulate.py --variant selector --switches 1 --series tb/practica_meta.csv --ticks 20000 --output evidence/rtl/selector/comparacion_meta_ancla/emulador.json
python3 tools/emulate.py --variant selector --switches 2 --series tb/practica_meta.csv --ticks 20000 --output evidence/rtl/selector/comparacion_meta_swing/emulador.json
python3 tools/comparar_meta_selector.py
```

El último comando verifica las huellas de las dos series, del firmware y de la
imagen, vuelve a contrastar cada traza con los modelos Python y recalcula el
resumen. La auditoría del emulador se realiza si los `emulador.json` archivados
están disponibles. Las pruebas se ejecutaron en macOS; no se ha comprobado la
ejecución en Windows.

[Resumen completo](resumen.csv) · [Posiciones durante el salto](salto_meta.csv) ·
[Huellas y trazabilidad](auditoria.json).
