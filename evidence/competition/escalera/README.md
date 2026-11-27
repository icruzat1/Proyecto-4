# Caja protegida y reserva de Ancla

Medición del 26 de noviembre de 2026. Las cifras son patrimonios simulados después de comisiones. El control físico es Ancla SW1. El binario individual de Caja protegida está en [firmware/caja_protegida/caja_protegida.bin](firmware/caja_protegida/caja_protegida.bin). El assembly, las diez trazas RTL y la huella del binario están en el mismo directorio.

## Reproducción desde VS Code

Abrir la carpeta `proyecto-4` y activar el entorno Python del proyecto. Los históricos preparados están incluidos en los subdirectorios de evidencia y el cálculo emplea los archivos locales. Estas órdenes reproducen la última tanda y verifican el programa en el simulador.

```sh
python experiments/escalera/probar_caja.py F
python experiments/escalera/comprobar_fpga.py caja_protegida
```

El primer comando acepta también `D`, `E` o `replicas`. Cada tanda contiene cinco intervalos aleatorios por empresa, 52 sesiones y 20.000 precios por ronda. El segundo necesita la cadena iCE40 y Verilator del proyecto. Se ejecutaron ambos en macOS. La prueba física de este binario y la ejecución en Windows siguen pendientes.

## Resultados

| Tanda con la escala ±25 % | Media Caja protegida | Mediana | Llegó a 15.610 al cierre | Llegó a 23.000 al cierre | Bajo 10.000 |
|---|---:|---:|---:|---:|---:|
| D | 12.841,56 | 12.576 | 9/25 | 1/25 | 6/25 |
| E | 11.870,12 | 12.404 | 8/25 | 0/25 | 8/25 |
| F, fijada antes de medir esta regla | 15.148,36 | 11.917 | 7/25 | 1/25 | 7/25 |
| Promedio de diez otras tandas | 12.645,96 | 12.276,1¹ | 7,6/25 | 0,6/25 | 7,7/25 |

¹ Promedio de las diez medianas. Los sorteos comparten parte de sus sesiones. El precio mínimo de SPI influye mucho en la media. Por ejemplo, al retirar la misma ronda de Apple en F, la media pasa a 11.831,46 para Caja protegida y a 11.770,38 para SW1.

Las medias por empresa, los resultados individuales y las métricas por tanda están en los archivos `caja_*_empresas.csv`, `caja_*_rondas.csv` y `caja_*_resumen.csv`. El diagnóstico de comisiones, los intervalos que se solapan y los máximos de patrimonio de Amplitud se conservan en `caja_comisiones.csv`, `caja_auditoria.json` y `techos_amplitud.csv`. Los criterios previos al sorteo F están en [protocolo_caja.md](../../../experiments/escalera/protocolo_caja.md).

El control SW1 con reserva tiene su propia [imagen verificada](firmware/reservasw/reservasw.bin). Repite la operación normal de SW1, con compras por etapas al entrar en la zona de precios 1–8. En los diez sorteos alcanzó 23.000 en 1,9 de 25, frente a 1,6 para SW1. Ambos promediaron cinco pérdidas de capital por tanda.
