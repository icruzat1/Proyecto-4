# Comparación pendiente de intervalos reales de 52 días

**Actualización:** Ignacio indicó asumir 20.000 ticks por ronda. Para este
criterio ya no se necesitan fechas: la comparación vigente utiliza ventanas de
20.000 precios consecutivos con `tools/evaluar_ventanas_20000.py`. La práctica
disponible solo permite una. Ver `../ventanas_20000_practica/README.md`. El
enfoque por fechas descrito abajo queda como antecedente, no como requisito.

Ignacio pidió medir Ancla, Swing v2, v2.1, v3 y v3.1 en varios intervalos
reales distintos de 52 días, con inicios al azar. La práctica autorizada,
`tb/practica.csv`, tiene 20.000 registros con solo `tick,price`: no contiene
fecha, hora, activos identificados ni cotizaciones adicionales después del
registro 19.999. Por ello no se pueden reconstruir múltiples intervalos reales
de 52 días con el archivo disponible. El enunciado no establece la equivalencia
entre 52 días y 20.000 ticks; la equivalencia usada en estudios anteriores es
un supuesto, no un hecho verificado.

La práctica completa sigue siendo una prueba real de 20.000 precios, ya usada
en el desarrollo, no una muestra de muchos mercados ni una estimación de
probabilidad. La segunda mitad reiniciada contiene 10.000 precios y sirve como
diagnóstico parcial; no demuestra el resultado de una ronda completa de 52 días.
La elección de Swing v3 para probar la conexión aprovecha que ya está en la
placa y no debe confundirse con la elección competitiva final.

## Evaluador preparado, aún sin intervalos reales nuevos

`tools/evaluar_intervalos_52.py` acepta un CSV explícitamente autorizado con
columnas `mercado,fecha_hora,precio`. Requiere fechas y horas ISO ordenadas por
mercado y precios enteros ya normalizados en 1..255; no inventa la normalización
de la maestra. La selección al azar es uniforme sobre los ticks con horizonte
completo. En modo `calendario` usa desde el instante sorteado hasta 52 días
después, sin incluir el extremo final. En modo `sesiones` usa 52 fechas con
datos, incluyendo la parte restante del primer día. No garantiza que no falten
sesiones o datos; esto debe comprobarse en la fuente de cada archivo.

Para cada intervalo, todas las estrategias reciben la misma secuencia, caja
10.000 y cero acciones. La orden se ejecuta en la siguiente cotización y cada
ejecución paga comisión 5. Se reportan patrimonio final con posiciones
valorizadas, órdenes, comisiones, máxima caída porcentual, no operar y la
referencia del testbench de comprar y mantener. El resumen cuenta resultados
por mercado y meta; no interpreta los intervalos solapados como independientes
ni atribuye sus frecuencias a probabilidades reales de competencia.

```sh
python3 tools/evaluar_intervalos_52.py --entrada ARCHIVO_AUTORIZADO.csv \
  --unidad calendario --rondas-por-mercado 12 --semilla 20261124 \
  --salida evidence/competition/intervalos_52/resultados
```

El evaluador pasó una prueba de infraestructura con 55 días artificiales de
precio constante: verificó tres ventanas de calendario, cuatro de 52 fechas
con datos, las mismas ventanas para las cinco estrategias y el rechazo de datos
insuficientes. Este ensayo de infraestructura no es un mercado ni un resultado
financiero. El motor reprodujo además el patrimonio de las cinco versiones en
la práctica completa. **No se ejecutó el evaluador sobre históricos externos o
el archivo de práctica solo META mientras no estén autorizados.**
