# Estrategias nuevas para la competencia

Se fija esta comparación antes de simular las nuevas políticas. Ancla SW1 y Ancla con umbrales porcentuales son controles. Se usan Netflix, Apple, Tesla, AMD y Meta, con idéntico peso por empresa.

| Familia | Decisión | Configuraciones |
|---|---|---|
| Inventario | El precio determina una fracción objetivo de cartera entre cero y ocho octavos. Un desvío de al menos 1/16 del patrimonio activa el ajuste de posición. | Bandas de anchura 256, 192 o 128 centradas en 128, o una banda centrada en la apertura y con anchura igual a esa apertura. |
| Lotes | Cada uno de tres lotes lleva su máximo mientras espera, compra al acumular un descuento y vende al obtener su propio porcentaje de recuperación desde el precio ejecutado. | Divisores iniciales 16, 32 o 64, con los otros lotes al doble y al cuádruple del porcentaje. |
| Canal | Tras superar en dos unidades el máximo de los bloques terminados, se entra. La salida requiere cruzar dos unidades bajo el mínimo de la mitad de esos bloques. | Ventanas de 4, 8 o 16 bloques de 256 precios. |
| Inventario continuo | La fracción objetivo cambia continuamente con el precio. Se ajusta la posición al desviarse en 1/16 del patrimonio. | Anchuras 256, 192 y relativa a la apertura. |
| Lotes con reserva | Dos lotes trabajan durante oscilaciones pequeñas y medias. El tercero conserva la mitad de la caja inicial para una caída fuerte y espera el primer rebote. Los tres pueden acumular o vender en bloques de 63. | Tres combinaciones de descuentos y ganancias objetivo que figuran en el modelo. |
| Reversión en un canal | Compra en el cuarto inferior y vende en el cuarto superior del rango de los últimos cuatro bloques terminados, si su amplitud alcanza cuatro unidades. | Bloques de 16, 64 y 256 ticks. Venta libre o salida con dos unidades de margen o con deterioro superior a dos amplitudes. |

La caja inicia en 10.000, la posición en cero, el coste es 5 por orden efectivamente ejecutada y cada orden pide hasta 63 acciones al siguiente precio. El patrimonio final valora las acciones al último precio. La última decisión queda pendiente al concluir la ronda. La referencia de comprar y mantener reproduce la valoración del testbench.

En una primera exploración se observó rotación elevada al pasar bruscamente entre octavos y poca capacidad de compra en lotes limitados a 63 acciones en total. A partir de ese diagnóstico se añadieron el inventario continuo y los lotes con reserva antes de abrir la evaluación posterior. A petición de Ignacio, se repite desde cero la clasificación oficial usando únicamente rondas que empiezan desde el 1 de enero de 2022, y terminan antes de 2024 para elegir parámetros.

Para cada empresa se calcula la frecuencia de alcanzar 15.610 más la de alcanzar 23.000 menos la de cerrar bajo 10.000. Primero se promedian las cinco empresas y después las dos escalas causales ±25 % y ±50 %. Desempatan las medianas por empresa y el orden publicado. La escala por extremos de toda la ronda solo sirve de sensibilidad.

Se congelan los nombres en `seleccion.csv` y se ejecutan desde 2024, incluida la fecha adicional de Meta. Esas fechas se conocían por estrategias anteriores. Cada reserva contiene 20.000 observaciones de 52 sesiones desde 2022. La primera tanda se separa del desarrollo 2022–2023, pero su calendario admite sesiones de estudios auxiliares anteriores. La segunda excluye todas las sesiones de la primera para esa empresa. Se mide y publica cualquier coincidencia con esos otros estudios. Se comparan fechas idénticas, arranque en frío y entradas causales. Se informa del resultado de la candidata principal aunque otra finalista resulte mejor. La práctica oficial solo se usa como prueba técnica.

Perold y Sharpe (1988) estudian cómo cambia la exposición de una cartera al rebalancearla. La regla de inventario ensayada aquí adapta ese principio a un precio entero acotado por el protocolo. El canal utiliza máximos y mínimos anteriores según la definición de canales de precio de StockCharts. Los porcentajes y horizontes de este ensayo son propios.

Tras el primer contraste de las cinco familias se añadió la reversión dentro del canal como sexta hipótesis. Se informa ese cambio porque el panel auxiliar desde 2024 ya se había consultado para las cinco primeras. La selección definitiva de las seis usa solo el desarrollo 2022–2023. El resultado oficial solicitado es una muestra de 25 rondas, cinco por empresa, con media aritmética por empresa y del conjunto. Se fija la semilla 2026112501 antes de observar cualquiera de sus resultados. Se sortean primero las fechas admisibles desde 2024 para mantenerlas separadas del ajuste, y después una hora de inicio válida en cada fecha. Las cinco fechas de una empresa no pueden solaparse. Las prácticas quedan fuera de todas estas estadísticas.

- [Perold y Sharpe, Dynamic Strategies for Asset Allocation](https://rpc.cfainstitute.org/research/financial-analysts-journal/1988/dynamic-strategies-for-asset-allocation)
- [StockCharts, Price Channels](https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/price-channels)

Antes de calcular cualquier saldo del sorteo 2026112501 se añadieron dos familias al desarrollo. Giro sigue máximos y mínimos desde el último giro confirmado. Compra al recuperarse un porcentaje desde el mínimo y vende al retroceder desde el máximo. Se prueban seis combinaciones declaradas en `modelos.py`, inspiradas en la definición de eventos de cambio direccional de Aloud, Tsang, Olsen y Dupuis (2012). Expertos mantiene tres carteras virtuales de Ancla, canal y giro, y revisa cada 256 ticks si otra las supera en rentabilidad neta relativa por al menos 2 %. Se prueban horizontes de 1.024 y 4.096 ticks, y una variante que también puede pasar a caja. Cada decisión real sigue ejecutándose al precio siguiente. Son 31 configuraciones en ocho familias y dos controles. Se aplica el criterio de selección predefinido. El sorteo no se filtra por resultados ni se repite al ver sus importes. Algunos intervalos pueden compartir sesiones con el panel auxiliar de fechas conocidas desde 2024, que no se emplea para esta selección definitiva; se cuantifica ese solapamiento.

[Aloud y colaboradores, A Directional-Change Event Approach for Studying Financial Time Series](https://doi.org/10.5018/economics-ejournal.ja.2012-36)

También se fija, antes del primer cálculo oficial, una política de 28 estados estimados con históricos. Ocho cierres anteriores, la apertura y el precio actual definen el estado. Se aprende el retorno entre el siguiente tick ejecutable y 512 o 1.024 ticks después. Se promedian primero las ventanas y después las empresas; los cambios individuales se limitan a ±25 % para que un rebote extremo aporte una cantidad acotada. En desarrollo se excluye por completo del ajuste la empresa que se está puntuando. En la reserva se usa la tabla agregada de 2022–2023. Se fijan cuatro combinaciones de horizonte y umbral indicadas en `aprendizaje.py`. Son en total nueve familias, 35 configuraciones y dos controles. La semilla y el criterio de elección siguen fijos.

### Confirmación del diagnóstico de Apple

Después de cerrar la primera tanda se verificó sobre Apple de julio de 2022 que Ancla ya estaba sin acciones al alcanzarse el máximo. Se fija una única propuesta adicional, Ancla con núcleo. En la primera venta normal después de una compra mantiene hasta 2.500 divididos por el precio inicial, redondeados hacia abajo, y sigue el máximo desde esa señal. Vende ese remanente al retroceder un octavo desde el máximo. Las reglas especiales del precio bajo de Ancla siguen teniendo prioridad. No se fija ningún parámetro usando los resultados de la segunda tanda.

Para la segunda tanda se fija la semilla 2026112502 antes del sorteo y de la evaluación. Se toman cinco intervalos por empresa desde 2022, sin compartir sesiones con la primera tanda ni con la reconstrucción de Apple empleada para formular la hipótesis. La validación de Núcleo, Rango y Reserva sobre esta segunda tanda se informa separada de la primera. Algunos intervalos pueden coincidir con históricos antiguos de investigación. Se cuantifica esta coincidencia. Se conservan todos los resultados sorteados y se publican igualmente las cifras con banda ±50 %. La segunda tanda utiliza únicamente fuentes locales con huellas revisadas.

### Reproducir en la terminal de VS Code

Desde la raíz `proyecto-4`, con el intérprete Python del proyecto y los paquetes de análisis de históricos, las dos tandas se repiten con las series ya guardadas. Estos comandos utilizan rutas relativas en macOS y Windows.

```sh
python experiments/alternativas_52/confirmar.py
python experiments/alternativas_52/evaluacion.py reserva
```

El primer comando escribe las cuatro medias generales y los recuentos de cada tanda. Los archivos `cuatro_empresas.csv` y `confirmacion/cuatro_empresas.csv` contienen las medias por empresa en `evidence/competition/alternativas_52/`. El segundo comando evalúa los nueve finalistas y los dos controles de la selección original en las primeras 25 rondas. `sorteo25.csv` y `confirmacion/sorteo25.csv` conservan fechas, referencias y huellas. Las órdenes anteriores se comprobaron en macOS. La ejecución en Windows queda pendiente.

Para otra tanda se usa `datos_reserva.py` con las cuatro fuentes identificadas en `procedencia.json`, una nueva semilla y un directorio distinto. Se puede pasar `--excluir` con un manifiesto anterior para prohibir compartir sesiones por empresa. Después, `evaluacion.py reserva --sorteo DIRECTORIO` usa los nombres ya elegidos y escribe los resultados en ese directorio.
