# Estructura y respaldo del Proyecto 4

El repositorio conserva el código, las prácticas, los bancos de prueba, las distintas estrategias y sus experimentos. Las variantes anteriores y los resultados exploratorios se mantienen como antecedentes: no todos son necesarios para ejecutar la imagen seleccionada, pero sirven para reproducir comparaciones y defender las decisiones.

La práctica multimercado original está en `tb/practica.csv`. El banco original del curso permanece en `tb/original/`. La imagen de cuatro opciones y su evidencia están en `evidence/synthesis/selector4_display/` y `evidence/competition/selector4_display/`. Los resultados de laboratorio y las simulaciones se distinguen de la validación física en sus respectivos registros.

## Archivos temporales y evidencia física

Git ignora `build/`, las cachés de Python y otros archivos locales. `build/` contiene productos de simulación y compilación; los comandos de prueba los vuelven a crear cuando corresponde. No se ignoran los archivos de evidencia por extensión: los registros, bitstreams y datos archivados en `evidence/` pueden formar parte del repositorio.

El archivo `.gitattributes` conserva los bytes originales sin convertir los saltos de línea al pasar entre Windows y macOS. Esto protege las huellas SHA-256 usadas para verificar código, series y evidencia.

Antes de limpiar `build/`, se conservaron las lecturas y registros de programación de la FPGA en `evidence/physical/respaldo_flash_mac.zip`. El ZIP contiene las rutas originales `build/flash_mac/...` y se verificó contra los 434 archivos de origen. Una copia de esas lecturas también permanece en `build/flash_mac/` en el Mac donde se hizo la limpieza; esa copia local no se sube a Git.

Para inspeccionar el ZIP sin sobrescribir resultados existentes, extraerlo en una carpeta nueva desde la raíz del repositorio:

```sh
mkdir -p build/recuperacion_flash
python3 -m zipfile -e evidence/physical/respaldo_flash_mac.zip build/recuperacion_flash
```

En Windows PowerShell, usar `New-Item -ItemType Directory -Force build/recuperacion_flash` y reemplazar `python3` por `py -3`. Los archivos extraídos quedarán bajo `build/recuperacion_flash/build/flash_mac/`.

También se preservaron datos y procedencia que solo estaban en carpetas de trabajo:

- `evidence/competition/cosecha/insumos_piloto/`: tres conjuntos de precios y sus metadatos.
- `evidence/competition/ancla_maestra/ensayo_previo_fuera_del_curso/`: registros de una investigación anterior, claramente identificados como ajenos al conjunto oficial del curso.

## Respaldo completo de compilaciones anteriores

En el Mac donde se realizó la limpieza quedó `Proyecto4_respaldo_build_2026-11-27.tar.gz` en la carpeta superior a `proyecto-4`. Contiene el `build/` completo previo a la limpieza: 4.236 archivos verificados con SHA-256. Es un respaldo local, no forma parte del repositorio y no se descargará al clonar Git. Para examinarlo sin modificar la carpeta de trabajo, extraerlo en otra carpeta:

```sh
mkdir -p ../recuperacion_proyecto4
tar -xzf ../Proyecto4_respaldo_build_2026-11-27.tar.gz -C ../recuperacion_proyecto4
```

En PowerShell se puede crear la carpeta con `New-Item -ItemType Directory -Force ..\recuperacion_proyecto4` y ejecutar `tar -xzf ..\Proyecto4_respaldo_build_2026-11-27.tar.gz -C ..\recuperacion_proyecto4`. El respaldo contiene resultados intermedios y versiones antiguas de informes; el PDF de comparación más reciente disponible al hacer la limpieza se encuentra en `output/pdf/`.

## Comprobaciones después de la limpieza

El 27 de noviembre de 2026 se ejecutaron en macOS, sobre una copia del proyecto sin `build/` y con Python 3.9.6 y OSS CAD Suite:

- `python3 tools/check_all.py`: 43 pruebas unitarias de Python, pruebas de componentes RTL, 271 transferencias SPI y simulaciones de 100 ticks para baseline, shift y window, todas aprobadas.
- `python3 tools/probar_selector4_display_pines.py`: ocho simulaciones de la red extraída del bitstream, dos tramos para cada una de las cuatro opciones, con 400 respuestas correctas por caso.
- Una prueba de commit y push a un repositorio local vacío permitió comprobar la preparación de los archivos y el historial. No demuestra acceso al GitHub real.

Ninguna de estas pruebas programó una placa. El bloqueo intermitente observado físicamente al alternar varias veces el selector sigue sin explicación; las simulaciones no lo descartan. La ejecución en Windows continúa pendiente.

## GitHub

El repositorio configurado es `icruzat1/Proyecto-4` y debe mantenerse privado. Usar exclusivamente la cuenta `icruzat1`. Antes de subir cambios, revisar `git status` y el contenido preparado; no forzar la subida si el remoto contiene cambios que aún no están incorporados.

Desde la raíz del repositorio, después de comprobar la cuenta autorizada en el programa que vaya a autenticar la subida:

```sh
git status --short --branch
git remote -v
git add -A
git diff --cached --stat
git commit -m "Organiza Proyecto 4 y conserva evidencias"
git -c credential.username=icruzat1 push origin main
```

La identidad configurada para los commits no confirma por sí sola qué cuenta se utiliza para autenticar el `push`. Si se produce un error o se informa que el remoto avanzó, no forzar la operación: revisar primero el mensaje y los cambios remotos.
