# Giro32-R: experimento sin modificar el selector

Giro32-R conserva el rebote de Giro32 y cambia únicamente las salidas. Sobre una posición, la entrada real y el máximo posterior están en RAM. Envía una venta si el precio cae 12 desde la entrada; si llegó a subir 24 y ya retrocedió 12 desde su máximo; o al detectar el retroceso del bloque alcista a un precio al menos 16 sobre la entrada. Todas las órdenes se ejecutan al precio siguiente: no son stops de precio garantizado. Máximo 63 acciones en cartera, 63 por orden, comisión 5, sin reinversión por lotes extra.

Orden del trabajo: protocolo → ajuste exclusivo a Giro → archivo de elección → comparación con las otras estrategias y pruebas del diseño fijo. Las cuatro Swing y Ancla son las implementaciones originales del proyecto. No se modificó la entrega ni se grabó la Go Board.

Desde la raíz del repositorio, en macOS o Windows, con un intérprete Python 3.10+ y las dependencias instaladas (numpy, numba; pandas, pyarrow y python-dateutil para el sorteo; reportlab y pypdf para el PDF):

    python experiments/giro32_mejora/ajustar.py
    python experiments/giro32_mejora/comparar.py
    python experiments/giro32_mejora/verificar_hw.py

El segundo comando utiliza el archivo de precios y las fechas archivados: no necesita red ni Parquet. El tercero requiere OSS CAD Suite (Verilator, Yosys, nextpnr-ice40 e icepack); simula y empaqueta el diseño pero no accede al programador. Para repetir también la creación opcional de las entradas históricas:

    python experiments/giro32_mejora/reservar.py RUTA_A_PARQUETS

Se necesitan panel.parquet y los dos HF documentados en evidence/competition/feedback_23k/. Se verifican identificadores de contenido. Las ventanas y hashes resultantes están en evidence/competition/giro32_mejora/. El cupo objetivo es de 12 tramos para cada uno de los dos activos con historial largo y hasta 2 para cada uno de los otros seis; si el calendario no permite completar un cupo, se conserva lo que cabe. Se excluyen las fechas por activo de los 60+26+40 históricos de Giro y de ventanas_52; no se afirma que esas fechas fueran inéditas para cualquier otro estudio del repositorio.

La reproducción local, la comparación y la síntesis se ejecutaron en macOS. El código usa rutas relativas para Windows; ese sistema no se ensayó. Para añadir el anexo al informe preservando el documento de partida, pasar una copia del informe que ya tenga la página «Rondas de 20.000 ticks» y aún no tenga este anexo:

    python experiments/giro32_mejora/informe.py BASE.pdf SALIDA.pdf
