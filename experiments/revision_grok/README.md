# Revisión de Grok, 27 de noviembre

`crear_informe.py` genera dos páginas con datos de los CSV del repositorio y las anexa a la versión de 72 páginas de la comparación. Comprueba las cantidades de ventanas, el texto y la geometría de las páginas anteriores, los metadatos, los marcadores y los adjuntos. Necesita Python, matplotlib y pypdf; los paquetes se pueden instalar con `python -m pip install matplotlib pypdf`.

```sh
python3 experiments/revision_grok/crear_informe.py --base RUTA_AL_PDF_DE_72_PAGINAS --output RUTA_DE_SALIDA.pdf
```

En Windows se puede usar `py -3` en lugar de `python3`. La salida debe ser distinta de la base y esta debe tener exactamente 72 páginas. La versión anterior del PDF está en el historial Git (commit `8b78875`) y en la versión 23 del archivo de comparación. Los datos se leen de `evidence/competition/ancla_maestra/rondas_cinco.csv` y `evidence/competition/escalera/oficial_rondas.csv`; las escalas son supuestos, no resultados de la maestra física. La ejecución y la salida se validaron en macOS; Windows no se ha ejecutado.
