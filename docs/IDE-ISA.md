# IDE, ISA y detección heredada

Esta línea de investigación conserva tanto la enumeración del bus ISA como la vinculación de ISAPNP/ATAPI y los fallos de PIO. No se presenta una modificación del registro como si fuera un driver IDE nuevo.

La investigación histórica de XP486 (referencia conservada en el laboratorio privado), secciones 13.3 y 14, documenta el diagnóstico y distingue qué se observó en Server 2003 y qué se integró o comprobó en XP.

## Enumeración y vinculación

En la instalación usada por la investigación relacionada, el HAL creaba ROOT/ISA_HAL/0000 e ISA_HAL/PNP0A00/0. El hijo carecía de ServiceName y tenía Problem=1. ISAPNP.SYS y ATAPI.SYS estaban cargados, pero sus DriverObjects no tenían los DeviceObjects necesarios. Cargar un archivo de driver y vincular un dispositivo son hechos distintos.

Se identificaron dos cambios complementarios:
- Vincular *pnp0a00 con isapnp y su ClassGUID en CriticalDeviceDatabase, conservando la vinculación PCI.
- Mantener Start=0 para isapnp y atapi y activar LegacyDetection=1 en los parámetros de atapi.

[La receta de cinco valores](../patches/isa-ide/values.json) conserva el delta documentado. Es una descripción para reproducción privada, sin modificar el registro del equipo anfitrión.

## Qué probaron los ensayos

La prueba 10, sólo con la vinculación, no superó 0x7B: ISAPNP pasó a Problem=0 y creó dos DeviceObjects, pero ATAPI y Disk seguían sin dispositivos. LegacyDetection aislado también había fallado en controles anteriores.

La prueba 11 añadió LegacyDetection. Sin FPU se superó el 0x7B y apareció 0x12, cuya instrucción causante no quedó establecida. Al habilitar el 387 se observó el escritorio de **Server 2003** en la configuración APC Predator I Plus, Cyrix 486DRx2, 64 MiB y 86Box 7.0 documentada. Usó IDE integrado; XT-IDE no fue requisito de ese resultado.

La transferencia a XP añadió el bloque ISA486_BOOT_FIX a HIVESYS.INF. Se verificaron los cinco valores y que los otros 7.056 archivos de XP conservaran su contenido. ATAPI.SYS, ISAPNP.SYS y HAL no se sustituyeron para ese delta. SETUPREG.HIV ya tenía LegacyDetection=1 y TXTSETUP.SIF vinculaba *PNP0A00 con isapnp.

Esa verificación de contenido no equivale a una instalación nueva de XP desde la ISO ISA. El resultado positivo de Server 2003 conserva su propio alcance; no se transfieren sus offsets o certificados.

## Fallos de IDE PIO que siguen importando

Los fallos posteriores 0xA de la configuración SX2/487 se atribuyeron al acceso de REP INSW desde atapi a un destino con PTE cero, aunque IRP y MDL lo describían como mapeado, a IRQL 13. La causa inmediata del acceso sin mapeo se identificó; **no se estableció quién invalidó el PTE**. El arranque intermedio con PCI IDE no demostró que cambiar de controlador resolviera el fallo. Tampoco se atribuye causalidad al ratón PS/2 por su proximidad temporal.

Conservar los negativos 0x7B, 0x12 y 0xA, las premisas de FPU, CPU y placa, y la distinción entre error de enumeración y vida útil del buffer de PIO.

## Fuentes conservadas

- La receta original apply_isa_fix.py compara valores no planificados, conserva el origen y verifica checksum y bytes externos al cambio. Su orquestación de discos/VM permanece privada; la receta pública conserva los cinco valores y las condiciones del cambio.
- Informe XP486 (referencia conservada en el laboratorio privado): diagnóstico, controles y empaquetado.
- Variante CPU-gated v3.1 (referencia conservada en el laboratorio privado).
- Variante CPU-gated v4.1 (referencia conservada en el laboratorio privado).

Las variantes sin el bloque adicional ISA restauran el INF previo. No eliminan los drivers ni el soporte ISA propio de Windows.
