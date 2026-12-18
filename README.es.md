# Windows XP para 386

[English](README.md)

## Crear el CD de instalación de Windows XP para 386

Abre `WindowsXPOn386.pyw` para crear o comprobar la ISO desde Windows. Selecciona un CD de XP Professional SP3 x86 y tu NTOSKRNL de referencia privado. La app identifica la edición, comprueba los archivos de Setup y conserva los recursos de idioma compatibles. X14-73974 es la referencia probada en el 386. La validación de una edición comercial española sigue pendiente. [Guía y comprobación de tu ISO](docs/INSTALL-ISO.md).

## Reproducir el subconjunto de referencia desde el CD original

En Windows con Python 3.11 o posterior, usa tu ISO de XP Professional SP3 x86 inglesa VL X14-73974. Desde la raíz del repositorio ejecuta lo siguiente con un directorio de salida nuevo.

```powershell
python -m pip install -r requirements-source-media.txt
python tools/reproduce_reference_subset.py --iso "C:\medios\xp-sp3.iso" --out "PRIVATE\reference"
```

Se preparan las entradas, los cinco valores IDE/ISA y los componentes históricos. El verificador contrasta los resultados con el catálogo de referencia. Conserva el directorio de salida en privado porque contiene archivos de Windows.

En dos ejecuciones con la ISO admitida, `REPORT.json` coincidió byte a byte (SHA-256 `b45dfe333f3b80685239889211f9e9e9b44a4043cb51eaa2a9d127967ffe0333`). Se obtuvieron nueve de las diez identidades de referencia. El inventario leyó los directorios de 28 CAB y detectó las dos rutas de NTDLL que comparten datos en el CD, además de la copia de NTOSKRNL en SP3.CAB. La prueba posterior de Setup identificó el kernel de referencia en memoria al arrancar el CD. Siguen pendientes el generador del kernel y la comprobación tras el primer reinicio desde el disco instalado. La salida de este comando aún no es una ISO de instalación para el 386.

**La referencia clásica es la base de desarrollo seleccionada.** La copia privada de esta referencia volvió a mostrar el escritorio, la barra de tareas y la papelera en un 386. La selección está en [project-baseline.json](project-baseline.json); su alcance está en [BASELINE](docs/BASELINE.md).

La investigación se centra en IDE/ISA, funcionamiento sin CPUID, BSWAP y CX8. Se mantienen C, Strict, Performance y RC5 como referencias independientes. RC5 y los experimentos posteriores conservan su documentación y herramientas; no sustituyen automáticamente la base clásica.

**El repositorio todavía no reconstruye la referencia clásica por sí solo.** Los binarios Windows y las recetas completas privadas no se distribuyen. La elección de una base que llegó al escritorio no elimina esa dependencia ni convierte una receta cuya publicación fue bloqueada en material publicable.

La [preparación desde fuentes y la ISO original](docs/SOURCE-BUILD.md) ya genera trece auxiliares, prepara catorce entradas verificadas y aplica los cinco valores IDE/ISA. Incluye BSWAP, detección sin CPUID y modelos XADD/CMPXCHG/CX8, con verificador separado. Seis componentes del subconjunto de referencia coinciden con los originales; la integración y los contratos de ejecución siguen abiertos. Estos bancos no están admitidos como sustitutos universales Strict o Performance.

Los [generadores de componentes](docs/COMPONENT-GENERATORS.md) reconstruyen **NTDLL, KSECDD y ADVAPI32 con los hashes históricos** desde esas entradas originales. NTOSKRNL sigue pendiente de composición. Los candidatos por CPU conservan las instrucciones nativas; el selector automático y las garantías de ejecución siguen abiertos. La reconstrucción histórica es una comprobación de identidad y no un paquete admitido para instalación.

La [etapa fuente de NTOSKRNL](docs/KERNEL-SOURCES.md) genera un índice independiente ligado al original, una búsqueda x86 de 377 bytes y mapas de publicación/recuperación. Incluye modelos de admisión y verificación separada; **no emite todavía el kernel ni cierra el adaptador real de Windows**.

| Contenido | Referencia |
|---|---|
| Base seleccionada, evidencia y límites | [BASELINE](docs/BASELINE.md), [selector](project-baseline.json) |
| Identidades de diez componentes de referencia | [Catálogo de referencia](patches/reference/reference.json) |
| Verificación de componentes privados de la base | [verify_baseline.py](tools/verify_baseline.py) |
| Uso y dependencias de reproducción | [REPRODUCIBILITY](docs/REPRODUCIBILITY.md) |
| Generadores desde fuentes, ISO original y límites | [SOURCE-BUILD](docs/SOURCE-BUILD.md), [entradas originales](patches/reference/original-inputs.json), [procedencia](SOURCE-ORIGINS.json) |
| Construcción NTDLL/KSECDD/ADVAPI32 y estado del kernel | [COMPONENT-GENERATORS](docs/COMPONENT-GENERATORS.md), [constructor](tools/build_reference_components.py), [verificador](tools/verify_reference_components.py) |
| Fuentes de despacho/admisión/recuperación NTOSKRNL | [KERNEL-SOURCES](docs/KERNEL-SOURCES.md), [generador](tools/generate_kernel_sources.py), [verificador](tools/verify_kernel_sources.py) |
| RC5 histórico | [Catálogo](patches/rc5/catalog.json), [entradas](docs/RC5-INPUTS.md), [validación](docs/RC5-VALIDATION.md) |
| IDE/ISA | [Investigación](docs/IDE-ISA.md), [cinco valores](patches/isa-ide/values.json), [comprobador](tools/isa_ide.py) |
| Sin CPUID | [Detección y límites](docs/WITHOUT-CPUID.md) |
| CX8, SList e Interlocked | [Contratos y contraejemplos](docs/CX8.md) |
| Publicación y dependencias privadas | [PUBLICATION](docs/PUBLICATION.md), [NOTICE](NOTICE.md) |

Verifica los componentes expandidos de la referencia clásica que ya tengas legítimamente, con los nombres del catálogo:

    python tools/verify_baseline.py PRIVATE/reference-components

El comando usa la base seleccionada y comprueba todos los tamaños y SHA-256 del subconjunto declarado. No modifica Windows, no reconstruye el parche y no certifica su ejecución. Un kernel C, RC5 o B2 diferente se rechaza aunque se renombre como la referencia clásica.

Las pruebas públicas son sintéticas y no necesitan Windows:

    python -m unittest discover -s tests -v
    python tools/check_sources.py

Los constructores build_rc5.py y build_media.py siguen siendo explícitamente de RC5. Seleccionar la referencia clásica no cambia sus recetas ni los convierte en constructores de la referencia clásica. Las rutas nativas de 486 y Pentium deben conservarse y comprobarse en las futuras derivadas; no se trasladan sus certificados a esta referencia histórica.

No se distribuyen ISO, discos, Windows, ROM, RAM, perfiles operativos ni recetas bloqueadas. El arranque normal y la integridad del volumen conservan obligaciones pendientes descritas en la guía de la referencia clásica. No se certifica una instalación nueva, MP, hardware físico ni una mejora global de rendimiento.
