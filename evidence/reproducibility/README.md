# Arranque desde un checkout limpio

La prueba exportó fuentes sin `build/` ni `sw/trade.hex`. Detectó que `build --variant window` necesitaba por accidente el HEX base que había quedado de pruebas anteriores: Yosys elabora primero el valor por defecto de `pochoco_soc.MemFile` antes de derivar la instancia del top.

Se corrigió exclusivamente `assemble_firmware` en `tools/project.py`: ahora también regenera siempre el HEX baseline predeterminado antes de compilar cualquier variante. Las imágenes propias de cada variante, sus argumentos de compilación, el assembly, el RTL y el testbench no cambian.

Las simulaciones completas y de estrés se habían ejecutado con el runner anterior. Su archivo exacto se conserva como `project_before_clean_build_fix.py` para verificar los hashes registrados; es una instantánea de procedencia, no un comando alternativo de uso. `tools/analyze.py` acepta ese hash histórico exclusivamente para el runner y sigue exigiendo coincidencia actual estricta de todos los archivos de firmware, RTL, testbench y referencia. La síntesis limpia y las simulaciones breves verifican el flujo corregido; no se atribuye a este cambio una nueva ejecución completa.

Los logs `clean_build.log` y `clean_sim.log` corresponden a la exportación limpia corregida. `clean_resources.json` permite comparar los recursos y SHA256 del bitstream con la compilación principal. `clean_build_before_fix.log` conserva el error reproducido.
