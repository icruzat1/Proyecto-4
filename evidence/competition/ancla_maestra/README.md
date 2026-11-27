# Ancla en los cinco mercados de la competencia

**25 de noviembre de 2026. Para la próxima prueba usaría Ancla original en SW1.** La comparación incluye exclusivamente Netflix, Apple, Tesla, AMD y Meta. Se probaron ocho variantes de Ancla en las mismas 127 ventanas. Cada una contiene 20.000 precios de minuto observados a lo largo de 52 sesiones, sin repetir sesiones dentro de un mismo activo. Distintas empresas pueden compartir fechas. La ronda parte con 10.000 de caja. Las órdenes se ejecutan al siguiente precio, admiten hasta 63 acciones y pagan 5 cuando se ejecutan.

| Empresa | Ventanas | Mediana SW1 | Mediana dos tramos | Mediana inicio al 25 % | Mediana comprar y mantener | SW1 alcanzó 15.610 |
|---|---:|---:|---:|---:|---:|---:|
| Netflix | 15 | 11.356 | 11.372 | 11.383 | 16.157 | 0 de 15 |
| Apple | 18 | 11.359,5 | 10.757,5 | 11.315 | 11.915 | 2 de 18 |
| Tesla | 6 | 12.434,5 | 12.612,5 | 12.727 | 9.993,5 | 2 de 6 |
| AMD | 45 | 13.090 | 12.851 | 13.085 | 13.583 | 15 de 45 |
| Meta | 43 | 11.421 | 11.727 | 11.465 | 11.891 | 4 de 43 |

La tabla usa la escala principal de banda ±25 %. Las otras dos conversiones de esos mismos minutos fueron banda ±50 % y extremos de la ventana llevados a 100–255. Las bandas usan el cierre de la sesión anterior. La conversión de la maestra y su minuto inicial se desconocen. La ronda de Apple del equipo terminó en 11.275 frente a 15.610 del ganador. Ese monto es una referencia y el objetivo equilibrado del proyecto es 23.000.

## Comparación con igual peso por empresa

Se obtiene primero, dentro de cada empresa, la fracción de rondas que cumplió la condición. Las cifras son el promedio de las cinco fracciones. Cada empresa aporta el 20 %, con independencia de sus años disponibles.

| Regla | Al menos 15.610 | Al menos 23.000 | Cierre bajo 10.000 |
|---|---:|---:|---:|
| Ancla original | 17,4 % | 7,4 % | 28,0 % |
| Dos tramos | 10,8 % | 5,6 % | 24,9 % |
| Segundo tramo confirmado | 12,1 % | 3,6 % | 27,1 % |
| Omitir compras menores de ocho acciones | 17,4 % | 7,4 % | 28,0 % |
| Venta defensiva | 14,8 % | 6,5 % | 32,3 % |
| Entrada por rebote | 16,4 % | 8,5 % | 27,6 % |
| Salida tras retroceso | 11,4 % | 8,3 % | 29,2 % |
| Compra inicial del 25 % | 16,3 % | 7,4 % | 27,5 % |

En 35 ventanas que empiezan a partir de 2024, la entrada por rebote llegó a 23.000 con una frecuencia equilibrada de 16,5 % frente a 14,0 % de SW1. En los 92 intervalos anteriores ambas alcanzaron el 4,1 %. La mejora depende del período y la hipótesis de escala. Las seis ventanas de Tesla incluyen dos de 2016–2017, dos del segundo semestre de 2022 y dos de 2026. De las cinco empresas, Tesla tiene la cobertura más pequeña. [Resultados por empresa, período y escala](por_empresa_cinco.csv) · [Comparación equilibrada](equilibrado_cinco.csv)

## Qué enseñan los históricos y la maestra

- En Netflix comprar y mantener superó a SW1 en 11 de 15 fechas. La mediana de la diferencia emparejada fue 4.087 a favor de mantener. SW1 tenía acciones durante el 21,6 % de los ticks en la ronda mediana. Abrir con un cuarto de la caja mejoró 6 cierres y empeoró 9. Esta compra se fijó después de ver la exposición de Netflix. Es un ensayo sobre fechas conocidas. [Regla y alcance](../../../experiments/ancla_maestra/inicio_parcial.md)
- En las 127 ventanas, la mediana de comisiones totales bajó de 55 con SW1 a 40 al exigir lotes de ocho acciones para compras ordinarias. Ambas reglas cerraron por debajo de 10.000 en 34 fechas. En las 21 rondas cuyo precio cayó en ambas mitades, dos tramos superó a SW1 en dos. En las 31 que bajaron y luego subieron lo superó en 15. Estas direcciones se miden al cierre sobre el byte en escala 100–255 y los empates de precio quedan separados. [Simulaciones por ventana](rondas_cinco.csv) · [Diagnóstico por trayectoria](trayectorias_cinco.csv)
- En Apple julio de 2022, nuestra Fila 5 marcó 9.772 el día 50 y cerró con 11.275. Con dos fuentes públicas ninguna de las reconstrucciones ensayadas reprodujo ambos saldos. La ventana pública que comienza el 12 de julio de 2022 arrojó 11.383 para SW1 en banda ±25 %. En las fotografías de Tesla enero y Meta febrero el equipo fue observador. El archivo de Meta reproduce el precio y el benchmark del corte. [Observaciones de la maestra](observaciones_maestra.json)
- Se verificó en simulación la imagen individual experimental de dos tramos con 80.000 ticks de la práctica obligatoria y tres series de Meta, AMD y Tesla. El ruteo alcanzó 47,21 MHz y la peor latencia observada fue de 544 ciclos sobre 2.262. El selector físico conserva Ancla original en SW1. [Verificación del firmware](hardware.json)

## Reproducción en VS Code

Desde la raíz de proyecto-4, con Python 3 y NumPy, estos comandos recalculan las ocho alternativas usando los archivos de precios comprimidos del repositorio. Se ejecutaron en macOS. En Windows se puede usar el lanzador py.

```sh
# macOS
python3 experiments/ancla_maestra/sintesis.py

# Windows
py -3 experiments/ancla_maestra/sintesis.py
```

El programa comprueba las cinco empresas, las tres escalas, los 20.000 ticks, las huellas de precios, la ausencia de solapamientos dentro de un activo y la paridad con los cierres previos disponibles. Escribe los resultados de las ocho variantes por activo, por ventana y para los cortes de 2022, antes de 2024 y desde 2024. En esta última división hay 92 y 35 ventanas.

Los archivos de series son ancla_cierre/precios.npz, anteriores_mercados.npz, confirmacion_mercados.npz y tesla_2022_mercados.npz. Sus manifiestos contienen fechas y huellas. Las primeras 67 ventanas proceden del panel ancla_cierre. Las 44 anteriores corresponden a AMD y Meta en 2017–21. Para 2016–17 se obtuvieron 14 ventanas de las cinco empresas. Se añadieron dos bloques de Tesla de 2022 cuyos precios ajustados y fechas se cotejaron con las dos huellas publicadas en el ensayo anterior de Tesla. Las 18 ventanas iniciadas en 2022 se muestran por separado.

Para regenerar los archivos adicionales desde las cotizaciones originales se necesitan pandas y PyArrow, además de los datos con la huella registrada. La carpeta FUENTES incluye hf_AMD.parquet y hf_META.parquet. Para las ventanas de Tesla se usan el ZIP UCSD completo y la muestra pública del segundo semestre de 2022. [Manifiesto de AMD y Meta](fuente_anteriores.json) · [Manifiesto 2016–17](fuente_confirmacion.json) · [Manifiesto original Tesla 2022](../ancla_entrada/fuente_externa.json)

```sh
python3 experiments/ancla_maestra/historicos.py preparar anteriores FUENTES
python3 experiments/ancla_maestra/historicos.py preparar confirmacion FUENTES --ucsd FUENTES/nasdaq100.zip
python3 experiments/ancla_maestra/historicos.py preparar tesla_2022 FUENTES/stocks_sample_2022H2.zip
```
