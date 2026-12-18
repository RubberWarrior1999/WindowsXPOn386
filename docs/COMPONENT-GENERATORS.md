# Generadores de componentes desde las entradas originales

Se reconstruyeron **ADVAPI32.DLL, KSECDD.SYS y NTDLL.DLL con los hashes exactos de la referencia clásica** a partir de los archivos originales identificados de la ISO del usuario. Los constructores no leen las salidas históricas, recetas binarias bloqueadas ni herramientas de VM. Las referencias privadas se usaron para contrastar identidad; los binarios Windows no se publican.

NTOSKRNL sigue pendiente. Las seis identidades originales que ya coincidían, más estos tres componentes reconstruidos, permiten obtener nueve de los diez archivos del subconjunto de referencia. No constituyen una instalación de referencia completa ni una ISO arrancable.

## Construcción histórica para comprobar identidad

Python 3.11 o posterior, biblioteca estándar. Obtén primero las catorce entradas expandidas siguiendo [SOURCE-BUILD](SOURCE-BUILD.md). Desde la raíz del repositorio:

    python tools/build_reference_components.py --inputs PRIVATE/reference-preparation/inputs --mode historical-reference --plan
    python tools/build_reference_components.py --inputs PRIVATE/reference-preparation/inputs --mode historical-reference --output PRIVATE/reference-components
    python tools/verify_reference_components.py PRIVATE/reference-components --inputs PRIVATE/reference-preparation/inputs

PRIVATE debe existir y la salida debe ser nueva. El resultado contiene tres componentes privados y COMPONENTS.json, que mantiene NTOSKRNL y las admisiones abiertos. No se instalan archivos ni se modifican ISO. El verificador independiente rechaza un recibo que afirme instalación, admisión Strict/Performance, prueba CPU o reconstrucción completa.

El modo histórico reproduce la especialización 386 de la referencia, incluidos sus límites conocidos. No acepta un parámetro de CPU nativa que pudiera quedar ignorado. **No uses estas salidas como paquete de instalación admitido.**

| Componente | SHA-256 del componente reconstruido |
|---|---|
| ADVAPI32.DLL | a74a22932807583d118cc2442a8e2f84ed89c4dc75bf5a01e64257d2028bb026 |
| KSECDD.SYS | d97b1d5d4440aca21dbf7ba486fa2dad90401b8ea32f19fff805c21209d8c742 |
| NTDLL.DLL | b1e34cbe3f8cbe26f5aa3cf2c46f42c2ec33cb2640c532724134d375beae06f3 |

## Candidatos por CPU que conservan instrucciones nativas

Los perfiles se declaran explícitamente; no se detecta la CPU a partir de la ISO. Para preparar candidatos privados separados:

    python tools/build_reference_components.py --inputs PRIVATE/reference-preparation/inputs --mode cpu-candidate --target 486 --cpuid absent --output PRIVATE/candidate-486
    python tools/verify_reference_components.py PRIVATE/candidate-486 --inputs PRIVATE/reference-preparation/inputs
    python tools/build_reference_components.py --inputs PRIVATE/reference-preparation/inputs --mode cpu-candidate --target pentium --cpuid present --output PRIVATE/candidate-pentium
    python tools/verify_reference_components.py PRIVATE/candidate-pentium --inputs PRIVATE/reference-preparation/inputs

En 486 se conservan los BSWAP originales. KSECDD sólo toma sus rutas genéricas CPUID si se declara ausencia de esa instrucción. En el perfil capaz, ADVAPI32 y KSECDD quedan idénticos a los originales. NTDLL se conserva original en todos los candidatos por CPU, manteniendo sus instrucciones nativas CX8. La selección efectiva de CX8 debe basarse en la capacidad acreditada, no sólo en el nombre Pentium.

También se comprobaron las combinaciones 386 sin CPUID y 486 con CPUID. Cuatro perfiles pasaron el verificador separado y cuatro controles negativos rechazaron admisiones Strict falsas. **Son especializaciones de construcción, no el selector automático de una ISO universal.** El backend #UD de kernel, las capacidades reales, la recuperación y la integración siguen abiertos en los cuatro perfiles.

## Qué generan las fuentes y qué leen del usuario

- ADVAPI32: dos transformaciones BSWAP desde instrucciones 386 propias, un salto relativo y actualización de tamaño virtual/checksum. El MOV reubicado se lee del archivo original comprobado; no está incluido como un bloque Windows en las fuentes.
- KSECDD: las mismas transformaciones BSWAP y dos desvíos a caminos genéricos existentes para el perfil sin CPUID. El perfil capaz conserva CPUID y BSWAP originales. No se cambian permisos de sección, entradas, recursos ni reubicaciones.
- NTDLL histórica: rebase HIGHLOW, cinco funciones originales leídas de la entrada, envolturas de disposición, 41 llamadas directas comprobadas y reordenamiento de secciones/recursos. Los dos recursos conservan sus payloads originales. Los cuerpos Windows y sus recursos se leen privadamente; no se incluyen en el repositorio.
- NTOSKRNL: el módulo kernel_sources comprueba la entrada original, identifica las fuentes auxiliares disponibles y produce obligaciones concretas. build_kernel rechaza emitir un kernel mientras falte su composición; no produce un archivo parcial presentado como la referencia clásica.

Los [datos de enlace de componentes](../patches/reference/component-bindings.json) y de [disposición NTDLL](../patches/reference/ntdll-bindings.json) contienen tamaños, direcciones y hashes acotados. No son los manifiestos operativos históricos ni una conversión del payload de kernel bloqueado. El parser PE se preparó como fuente propia independiente y no incluye activación genérica de parches.

## Resultados negativos y contratos

La prueba simbólica de la sustitución individual BSWAP ESI demuestra permutación completa de bits, preservación de otros registros y FLAGS bajo el modelo ordinario de llamada ya documentado. No demuestra la seguridad de cualquier sitio de instrucción.

En el banco privado de software x86, 256 casos del bloque de dieciséis palabras produjeron los mismos 64 bytes que el bloque original. Sin embargo, los 256 casos difirieron en FLAGS y se observaron diferencias de ECX, EDI, EDX y ESI. El registro destino y la pila tampoco pueden suponerse muertos sin estudiar su contexto. Es una prueba de datos, **no equivalencia completa de estados ni prueba de Am386/i486**. Vivacidad, fallos intermedios, observadores y recuperación permanecen abiertos.

La reconstrucción histórica de NTDLL reproduce dos particularidades que requieren investigación:

- La sección .cx8e no declara permiso de ejecución. No se cambia ese permiso para ocultar o resolver la obligación. Su efecto efectivo depende del contexto de protección.
- El relleno histórico de los bloques antiguos cubre entradas exportadas, entre ellas RtlFirstEntrySList y RtlInterlockedPushListSList. La identidad exportada no cambia. Falta cerrar selección, referencias indirectas y alcance de ejecución; no se infiere que sean inalcanzables por ausencia de llamadas directas.

Por esas razones, la coincidencia de hashes no admite estas salidas bajo Strict o Performance. Las dos modalidades mantienen installable=false, strict_admitted=false y performance_admitted=false. No se ejecutó una nueva VM, no hay PIT ni ciclos ahorrados y no se transfieren los certificados de escritorio histórico.

## NTOSKRNL: siguiente cierre necesario

Se preparó una [etapa fuente independiente](KERNEL-SOURCES.md) de despacho y recuperación. Genera un índice, una búsqueda de candidatos y mapas de estado de publicación, con verificador separado. No enlaza el marco real ni emite NTOSKRNL.

El kernel de referencia es de 11.374.848 bytes, frente a los 2.188.928 de la entrada original. La comparación estática registra 74.038 bytes diferentes en el prefijo común y 9.185.920 bytes añadidos al archivo. Estas cantidades describen contenido distinto: no son bytes generados en esta entrega, espacio libre ni una receta de cambios.

Faltan fuentes y especificación reproducible del despacho, su selección de identidades y sitios, el marco KiTrap06, la admisión y la recuperación. También deben cerrarse el orden CPU/HAL, primer uso, referencias, permisos/residencia, alias, IF/LOCK, observadores, reentrada y las conclusiones UP/MP independientes. Los trece cuerpos auxiliares preparados no resuelven esos contratos.

La próxima implementación debe partir de la entrada original comprobada y componer esas fuentes sin importar el payload rechazado, trasladar offsets de otra base ni omitir integridad/firma. Si difiere del kernel histórico, tendrá identidad propia y necesitará nuevas pruebas. IDE/ISA, sin CPUID, BSWAP, CX8, rutas nativas, WATCHDOG, Strict y Performance siguen siendo requisitos de esa integración.
