# Swing30 v3 en la práctica del curso

La v3 cerró con **36.339** en la corrida continua de 20.000 precios. La v2 cerró con **33.794**. Las carteras partieron con 10.000 y cero acciones, ejecutaron cada orden al precio siguiente y pagaron 5 por ejecución. El patrimonio incluye las acciones restantes a su último precio.

## Regla de venta

Para una posición cuya primera compra se ejecutó por encima de 76, el firmware sigue el precio máximo desde que se abrió. Si ese precio llegó a superar la entrada en al menos 16 y luego cae 8 o más desde el máximo, el programa envía ventas sucesivas de hasta 63 acciones hasta quedar en efectivo. La compra especial a precio 76 o inferior conserva su salida previa. El código usa el precio, la primera entrada y el máximo ya observados en la placa.

La primera decisión distinta ocurrió en el tick 9.669. La entrada había sido a 164, el máximo a 190 y el precio cayó a 182. La v3 emitió una venta de 63. Las tres ventas se ejecutaron a 183, 184 y 182 en los tres ticks siguientes. La v2 inició su liquidación en el tick 9.774. Los precios de ejecución pueden diferir del umbral que activa la señal.

## Selección y comprobación posterior

Se compararon la v2 y once modificaciones individuales exclusivamente en los primeros 10.000 ticks de este experimento. Se probaron tres salidas por retroceso, dos refuerzos con mayor ganancia previa, dos límites de pérdida, dos salidas tempranas por falta de avance y dos objetivos fijos de ganancia en mercado tranquilo. Los nombres y parámetros exactos se encuentran en [desarrollo.csv](desarrollo.csv). Las columnas b1 a b4 son diferencias contra v2 en cuatro reinicios de 2.500 ticks.

Una candidata debía igualar o mejorar el cierre de la mitad inicial, mantener su caída máxima relativa a menos de dos puntos porcentuales adicionales o igualar ese límite, y perder frente a v2 como máximo en un bloque. Entre las admisibles se priorizó la mediana de las cuatro diferencias, luego la peor diferencia y finalmente el patrimonio de la mitad inicial. Los empates completos conservaban la primera regla, empezando por v2. La [selección fijada](regla_elegida.json) eligió la salida 16/8. El cierre de la mitad inicial fue 35.473 frente a 32.134. La mediana de sus cuatro diferencias fue cero.

Después de fijar la regla se repitieron la segunda mitad desde cero y el recorrido completo. La segunda mitad ya se había descrito en trabajos anteriores del proyecto. Es una comprobación cronológica de la regla nueva en una práctica conocida.

| Prueba | V2 | V3 |
|---|---:|---:|
| Ronda completa | 33.794 | 36.339 |
| Caída máxima relativa de la ronda | 26,27 % | 24,51 % |
| Órdenes y comisiones | 104 y 520 | 112 y 560 |
| Segunda mitad desde 10.000 | 11.863 | 11.863 |
| Reinicio 0–4.999 | 19.337 | 19.337 |
| Reinicio 5.000–9.999 | 15.264 | 16.886 |
| Reinicio 10.000–14.999 | 9.798 | 9.798 |
| Reinicio 15.000–19.999 | 12.109 | 12.109 |

La ventaja de la ronda continua se generó entre 5.000 y 9.999. En el tercer tramo, con la cartera acumulada, v2 perdió 1.443 y v3 perdió 2.018. En 31 ventanas de 5.000 ticks con inicio cada 500, la v3 mejoró nueve, empató en 21 y bajó en una. Las medianas fueron 12.426 y 13.824. Ambas alcanzaron 23.000 en 7/31 ventanas y quedaron bajo 10.000 en 8/31. Estas ventanas se superponen y son más cortas que la ronda completa.

[Resumen de pruebas y cartera](resumen.csv) · [Carteras por tick](carteras.csv) · [31 ventanas](ventanas_moviles.csv) · [Contribución por régimen](regimenes.csv). Para atribuir la variación de cartera entre t−1 y t, el régimen usa la diferencia de precio entre t−257 y t−1. Alza desde +8, baja desde −8 y lateral entre ambos. Los primeros 257 ticks aportan al grupo inicial. Las contribuciones suman el cambio neto de toda la ronda. El archivo del curso tiene las columnas tick y price. Los nombres de empresas de estudios históricos anteriores corresponden a esas otras series. La única serie de precios usada para esta evaluación es tb/practica.csv.

## Reproducir y usar las imágenes

Desde la raíz del proyecto o del ZIP extraído se probaron en macOS los siguientes comandos. La comparación de carteras requiere Python 3.9 o posterior. Las simulaciones, síntesis y autoprueba requieren OSS CAD Suite. La ejecución en Windows y con FPGA maestra física está pendiente.

```sh
python3 tools/evaluar_swing30_v3.py
python3 tools/evaluar_swing30_v3.py --rtl verilator
python3 tools/emulate.py --variant swing30_v3 --series tb/practica.csv
python3 tools/project.py build --variant swing30_v3 --tag candidata --archive
python3 tools/build_swing_selftest.py --variant swing30_v3
```

Las doce simulaciones del procesador (dos versiones por seis recorridos) aprobaron los cinco controles del banco y coincidieron con el modelo orden por orden. El emulador RV32E cotejó los registros internos de caja y acciones en los 20.000 ticks. Icarus repitió 512 ticks en cuatro estados. La v3 emplea 255 instrucciones. A 25 MHz, el máximo medido para publicar una decisión fue de 426 ciclos frente a un presupuesto de 2.262. La síntesis utilizó 1.252 de 1.280 celdas lógicas y 13 de 16 bloques de RAM. [Resultados del procesador](resumen_rtl.csv)

En el Mac conectado a la placa, el comando de la imagen de autoprueba es `python3 tools/diagnostico_flash_mac.py --prueba-swing30-v3`. El vector usa los 288 precios de los ticks 9.072–9.359 y ejercita la venta nueva. D2 encendido con D1 apagado indica éxito. Para recibir precios de la maestra, la imagen de competencia se selecciona con `python3 tools/diagnostico_flash_mac.py --program-swing30-v3`. La simulación de pines comprobó 288/288 respuestas de la imagen de competencia y terminó con D2 en la autoprueba. Esta entrega se evaluó en simulación.
