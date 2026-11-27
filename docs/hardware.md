> **Contexto histórico:** las alternativas de ventana y desplazamiento descritas aquí se midieron con la reversión 64/8/16. No son una medición de aceleración para Ancla en SW1; ver [informe del proyecto](../Proyecto_4_ARQ.pdf).

# Dos alternativas para acelerar el kernel numérico

Las variantes se seleccionan al compilar y no se activan simultáneamente en la comparación. El procesador sigue leyendo PRICE, llevando la cartera, evaluando el umbral y escribiendo DECISION. Ninguna variante decide comprar o vender por hardware.

| Variante | Definición Verilog | Cambio | Contrato del firmware |
|---|---|---|---|
| Base | Ninguna | ALU original; contador heredado opcional | Multiplica precio por 64 mediante seis ADD; ventana en RAM |
| Shifter | `P4_SHIFT` | Habilita SLL de 32 bits en ALU | Sustituye seis ADD por un SLLI de seis posiciones |
| Ventana | `P4_WINDOW` | Periférico para suma de ventana circular y diferencia escalada | Envía cada precio, espera BUSY=0, lee diferencia; conserva calentamiento y decisión en CPU |

## Alternativa A: desplazamiento izquierdo

`espino_alu.v` activa `operand_a_i << operand_b_i[4:0]` solamente con `P4_SHIFT`. El decodificador del curso ya entrega ALU_SLL para SLL/SLLI. La variante implementa todo el rango 0–31 del desplazamiento izquierdo; no habilita SRL/SRA. El ensamblador y el firmware deben impedir usar desplazamientos en la configuración base, porque el RTL original devuelve la suma por defecto para operaciones de desplazamiento deshabilitadas.

El ahorro esperado en el kernel precio×64 es de cinco instrucciones por tick donde se ejecute. El desplazador es combinacional y se evalúa en la misma etapa de ejecución de la ALU. Un desplazador general de 32 bits agrega multiplexores; su aceptación depende de la síntesis y del ruteo en el HX1K, que tiene poco margen en la base. La síntesis final confirma que cabe sin el contador heredado; sus cifras están en docs/resultados.md.

## Alternativa B: ventana circular por MMIO

Base sugerida `0x80020000`. La selección usa `addr[31] & addr[17]`; como los periféricos originales, la región tiene direcciones espejo. El firmware utiliza exclusivamente la base documentada. Al habilitar esta variante, las regiones de periféricos previos y SPI requieren `addr[17]=0`, evitando accesos simultáneos.

| Offset | Acceso | Descripción |
|---|---|---|
| `0x00` | Escritura | Precio nuevo en bits 7:0. Se acepta solamente con BUSY=0. Lectura devuelve cero. |
| `0x04` | Lectura | Diferencia con signo `64*precio_n − suma(precios anteriores, hasta 64)`, extendida a 32 bits |
| `0x08` | Lectura | Bit 0 BUSY; resto cero |
| Otros | Lectura/escritura | Lectura cero; escritura sin efecto |

Secuencia requerida: comprobar que la operación anterior terminó, escribir precio en +0, leer +8 hasta observar cero, leer +4. Una escritura durante BUSY se ignora; no hay cola. No se usa este comportamiento como mecanismo normal de flujo. La CPU tiene que alimentar una vez todos los precios, incluyendo los primeros 64, y omitir la señal de trading durante ese calentamiento.

En el flanco de aceptación se lee el valor antiguo y se escribe el nuevo en una RAM circular de 64×8 bits. En el flanco siguiente se calcula la diferencia con la suma **anterior**, se actualiza `suma = suma − viejo + nuevo`, se avanza el índice y BUSY vuelve a cero. Las lecturas MMIO son síncronas: una lectura en el mismo flanco de actualización observa los registros previos. Por eso se prescribe sondear BUSY antes de consumir el resultado. En Espino, las instrucciones de acceso separan naturalmente varios ciclos, pero el contrato no depende de ese detalle.

El contador se satura en 64. Antes de llenarse la ventana, la resta del valor antiguo se fuerza a cero. No se reinicia el arreglo RAM; solamente se reinician suma, contador, índice, resultado y BUSY. Esto permite inferir memoria de bloque y evita que valores no inicializados o remanentes tras reset se usen durante el calentamiento. Un reset en BUSY cancela la operación pendiente.

Para precios de 0–255, la suma máxima es 16.320 y cabe en 14 bits; la diferencia queda entre −16.320 y 16.320 y cabe en 15 bits con signo. Para la entrada válida del enunciado 1–255 y ventana llena, los extremos son −16.256 y 16.256. El RTL acepta y trunca cualquier escritura a ocho bits; la validación de precios 1–255 pertenece al protocolo de entrada.

## Pruebas reproducibles

Desde la raíz:

```sh
python3 tools/test_hardware.py
```

En Windows, usar `python` y configurar `OSS_CAD_SUITE` al directorio de la distribución para Windows. La ejecución real aquí se realizó en macOS; Windows sigue pendiente de validación.

| Testbench | Verificación | Resultado local |
|---|---|---|
| `tb_alu_shift_unit.sv`, base | 8.197 resultados, regresión de comparaciones; sin cambio en ALU sin macro | PASS |
| `tb_alu_shift_unit.sv`, shifter | 8.455 resultados; 32 desplazamientos, bits altos ignorados, todos los precios válidos con ×64, desbordamiento y operaciones previas | PASS |
| `tb_window_unit.sv` | 1.837 lecturas comprobadas; calentamiento, vueltas del anillo, signos, valores extremos, secuencia pseudoaleatoria reproducible, reset, reset en BUSY, escritura en BUSY, habilitaciones y truncado | PASS |
| `tb_window_bus.sv` | Selección MMIO y multiplexación de lectura registrada; ventana, periféricos originales, SPI y RAM sin interferencia | PASS |

Los logs originales están en `evidence/hardware/unit/`. La prueba de bus fuerza únicamente las señales de petición de datos para aislar el decodificador; no reemplaza las simulaciones posteriores de firmware completo sobre Espino. Los resultados de área, Fmax y latencia end-to-end deben tomarse de las ejecuciones de integración, síntesis y ruteo de cada variante, no de estas pruebas unitarias.
