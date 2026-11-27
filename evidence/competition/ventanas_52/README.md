# Comparación histórica de 52 sesiones

Ensayo local de cuatro estrategias y comprar al inicio y mantener. Semilla 20261118, capital inicial 10.000, comisión de 5, hasta 63 acciones por orden y ejecución al precio siguiente. Se calcula caja más acciones por último precio. Las prácticas oficiales se reproducen además con sus bytes originales.

## Precios y fechas

Los CSV comprimidos contienen el minuto UTC y el cierre con cuatro decimales. Las cotizaciones de 2026 provienen de las muestras de GetData Finance para AAPL, AMD y META del 26 de marzo al 25 de septiembre. Los identificadores Git del CSV original son fc231e8ba8ab6fd0baf22318b80c95d1df5f6851 (AAPL), 7f08cf6bb67a2ad4447b937d2af2371ef8e681aa (AMD) y c4e4f2804ba44a61d10c666ba118fb54c762b9c7 (META). Se conservaron los minutos publicados y se usaron los mismos dos períodos, sin solapamiento, para comparar las tres acciones.

Para NFLX se extrajo la columna NFLX de la muestra Nasdaq-100 de Qin et al. Copia Seanny123/da-rnn, data/nasdaq100_padding.csv, objeto 40ed88ef1d2b30d6b4bef6d2b6f248bb5fbba01f. La fuente interpola algunos minutos. Para fechar las 40.560 filas se contrastaron los cierres de sesión con Netflix_stock_history.csv de kalilurrahman/NFLXStockData (objeto 36e1452be313f94ba02863ec3952fd4dfc939d02), ajustando el factor de diez entre fuentes. La alineación concuerda antes de mediados de noviembre. El alineamiento más próximo sugiere que falta el 18 de noviembre. Se excluyó del sorteo toda la sección desde el 15 de noviembre. Se sortearon dos inicios en mitades diferentes de los inicios admisibles durante el tramo continuo. Ambas ventanas comparten fechas. El 22 de diciembre tenía solamente 180 observaciones y quedó fuera del archivo de cierres.

## Conversión y lectura

Para cada cierre p y primer cierre p0 se calcula round(128 + 127 × (p/p0 − 1) × 100/banda), con límites 1 y 255. La banda central de comparación es 25 %. Las otras dos, 15 % y 50 %, muestran sensibilidad. El precio de apertura fija la referencia y se mantiene toda la ronda. La fórmula exacta de normalización de la maestra se desconoce. El número de ticks en los límites aparece junto a cada resultado. Los tres cálculos por banda comparten precios y fechas. Son escenarios del mismo experimento.

La entrada parcial destina aproximadamente un cuarto del capital a la apertura, aumenta exposición tras un rebote del 6 % desde el mínimo seguido y emite ventas tras un retroceso del 10 % desde el máximo seguido. Es una referencia experimental en Python. El testbench y las imágenes de competencia son independientes de este análisis.

Desde la raíz de proyecto-4 ejecutar python3 strategy/ventanas_52.py. rondas.csv identifica cada intervalo. medianas.csv calcula primero la mediana de cada estrategia en cada mercado. controles.csv reproduce las dos series públicas originales. Para reducir sesgo de selección, las nuevas estrategias diseñadas a partir de estos resultados precisan fechas de validación adicionales.
