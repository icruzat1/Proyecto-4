# Requisitos del Proyecto 4 y alcance de la evidencia

Resumen elaborado a partir del enunciado facilitado por el usuario. El PDF original no se ha incorporado a este repositorio. Su copia disponible mediante un enlace personal de ChatGPT puede no ser accesible para el docente u otros integrantes. Incorporar el PDF original autorizado al repositorio o suministrar un enlace compartido por el curso cuando esté disponible. El documento impreso indicaba el 24 de noviembre; el equipo informó que la entrega y competencia se cambiaron al 27.

## Lo que exige el enunciado

- Diseñar un algoritmo para Espino y validarlo con la práctica, comparando patrimonio, órdenes, comisiones y pérdida máxima frente a no operar y comprar y mantener.
- Implementarlo en assembly RV32E, documentar registros, memoria y operaciones sin multiplicación ni división, y comparar las decisiones con la referencia.
- Medir instrucciones, ciclos, CPI y tiempo por tick; comparar con los plazos de las tres rondas.
- Identificar el kernel y comparar al menos dos alternativas de hardware frente a software, con recursos, frecuencia, rendimiento, Amdahl y roofline.
- Mantener a Espino en el ciclo de decisión, utilizar solo la serie recibida por SPI y conservar el RTL añadido y sus bancos de prueba.
- Explicar en el README cómo ensamblar, sintetizar, programar y reproducir las pruebas, con las versiones de herramientas.

## Alcance de lo archivado

- El selector de cuatro modos incluye Ancla en SW1 y cuenta con simulación RTL, por tick y evidencia de la última grabación física conocida. El [informe del proyecto](../Proyecto_4_ARQ.pdf) identifica sus archivos y métricas.
- Las comparaciones `baseline`, `shift` y `window` corresponden a la estrategia anterior de reversión 64/8/16. Esas cifras no son una comparación de aceleración medida para Ancla. La relación con la variante final debe explicarse y, si se necesita demostrar para SW1, medirse.
- La prueba física de Apple tuvo un resultado comunicado, pero no se guardaron todas las respuestas SPI de esa ronda. El bloqueo intermitente al cambiar pulsadores no se ha diagnosticado.
- Los datos históricos son simulaciones con escalas supuestas; la escala real de la maestra es desconocida. La ejecución en Windows sigue pendiente de validación.
