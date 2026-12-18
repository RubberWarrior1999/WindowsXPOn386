# Preparación desde la ISO original para reconstruir la referencia clásica

Avance posterior de esta etapa: [generadores de componentes](COMPONENT-GENERATORS.md) para NTDLL, KSECDD y ADVAPI32 con identidad de referencia, más perfiles nativos separados y verificación independiente. NTOSKRNL sigue abierto. Las cuatro transformaciones descritas como pendientes en el inventario inicial de abajo ya tienen tres construcciones de identidad; sus contratos de ejecución siguen sin admitirse.

Esta etapa pública genera auxiliares desde fuentes propias y prepara entradas verificadas de la ISO original proporcionada por el usuario. No lee recetas históricas, kernels modificados ni herramientas operativas del laboratorio. **Todavía no reconstruye el kernel de referencia ni una ISO instalable.**

## Resultado comprobado y dependencias abiertas

El perfil [original-inputs.json](../patches/reference/original-inputs.json) identifica la ISO Professional SP3 x86 inglesa VL X14-73974 y catorce entradas. El SHA-256 de la ISO es fd8c8d42c1581e8767217fe800bfc0d5649c0ad20d754c927d6c763e446d1927. Su nombre no acredita autenticidad ni licencia; los archivos Windows siguen siendo entradas privadas del usuario.

Se ejecutó la preparación con esa ISO: catorce entradas, 9.072.381 bytes expandidos, cinco valores IDE/ISA y trece auxiliares con 536 bytes de código generado. El verificador separado aceptó el resultado y el hash de la ISO permaneció igual. No se inició una VM ni se midieron ciclos en esta etapa.

Dentro del subconjunto de diez componentes de referencia:

| Relación con la ISO original | Componentes |
|---|---|
| Identidad exacta, reutilizables como entradas originales | KERNEL32.DLL, HAL.DLL, RSAENH.DLL, FIPS.SYS, NTLDR, NTDETECT.COM |
| Difieren de las entradas originales | NTOSKRNL.EXE, NTDLL.DLL, KSECDD.SYS, ADVAPI32.DLL |

La coincidencia de seis archivos no demuestra su compatibilidad autónoma con el 386: pueden depender del kernel y del despacho. Los diez archivos son un subconjunto, no el inventario completo de una instalación de referencia. Tampoco se infieren derechos sobre modificaciones heredadas por corregir CX8 o ampliar CPUID/386.

## Reproducir la preparación

Python 3.11 o posterior. Desde la raíz del repositorio, los bancos sintéticos sólo usan la biblioteca estándar:

    python -m xp386prep generate --out PRIVATE/helpers-386 --family 3 --fpu absent
    python -m xp386prep verify-bank PRIVATE/helpers-386

Crea primero PRIVATE. El directorio de salida debe ser nuevo. Los parámetros familia/FPU describen el banco sintético; no se detectan a partir de una ISO y no seleccionan una VM. Para otro banco usa otro directorio y parámetros explícitos.

Para leer la ISO se requiere Windows expand.exe y la dependencia opcional de [requirements-source-media.txt](../requirements-source-media.txt). No se descargan medios ni herramientas automáticamente:

    python -m pip install -r requirements-source-media.txt
    python -m xp386prep prepare --iso "PRIVATE/original-xp-sp3.iso" --plan
    python -m xp386prep prepare --iso "PRIVATE/original-xp-sp3.iso" --out PRIVATE/reference-preparation --family 3 --fpu absent
    python tools/verify_preparation.py PRIVATE/reference-preparation

El lector exige identidad completa de la ISO y de cada archivo, antes y después de expandir. No acepta Home, otro idioma o una edición distinta usando este perfil. El soporte futuro Home necesita su propia ISO y verificaciones; esta preparación no cambia la app de medios.

En un sistema sin expand.exe, proporciona los catorce archivos ya expandidos, con nombres mayúsculos y hashes del catálogo. No basta cualquier carpeta de XP:

    python -m xp386prep prepare --inputs PRIVATE/original-inputs --plan
    python -m xp386prep prepare --inputs PRIVATE/original-inputs --out PRIVATE/reference-preparation --family 3 --fpu absent
    python tools/verify_preparation.py PRIVATE/reference-preparation

La salida contiene inputs, isa-overlay, helpers, RECONSTRUCTION-PLAN.json y PREPARATION.json. No es un overlay completo de instalación: no lo copies sobre una ISO para presentarlo como parche final. Una interrupción ordinaria deja INCOMPLETE.json y el verificador la rechaza. No se sobrescriben salidas anteriores.

El verificador no importa el constructor: contrasta entradas contra el catálogo público, verifica hashes y conjuntos de archivos, comprueba la inserción ISA conservando los bytes originales, decodifica el banco y comprueba pila y ramas. Las siete variantes BSWAP incluyen una prueba simbólica de permutación de bits y preservación de registros y FLAGS bajo su contrato de llamada. Los hashes no constituyen una firma ni protegen frente a un repositorio alterado por completo.

## Contratos que deben conservarse

- Sin CPUID: el generador del detector consulta CPUID sólo tras la prueba ID; contempla AC y capacidad CX8 por separado. Su comportamiento debe cualificarse para cada CPU y contexto antes de integrarlo. La identidad CPUID sintética no emula FPU ni acredita hardware real.
- Rutas nativas: el modelo mantiene BSWAP, XADD y CMPXCHG nativos para el 486 cualificado, incluso sin CPUID; CX8 nativo exige la capacidad CPUID.CX8. El selector de ejecución y sus regresiones aún no están enlazados al kernel de referencia.
- BSWAP: siete registros, excluyendo ESP. La prueba supone llamada ordinaria, TF/RF/VM/NT desactivados y pila válida no fallable. No demuestra equivalencia universal en cualquier sitio de instrucción.
- XADD/CMPXCHG/CX8: los núcleos CLI son candidatos CPL0 UP, con memoria ordinaria residente y escribible, pila válida y exclusión de observadores fuera del dominio. CLI no demuestra MP, NMI, DMA ni recuperación ante fallo parcial. La preservación de IF, FLAGS y retorno se distingue de atomicidad y progreso.
- CX8: comparación completa antes de publicar, rechazo conservado de dos CAS parciales, del auxiliar universal y del bit de puntero SList como lock general. No se implementan spinlocks independientes por DLL.
- IDE/ISA: se insertan sólo los cinco valores documentados, conservando el resto de HIVESYS.INF. El resultado de archivo no acredita enumeración ni enlace del driver en ejecución.

Strict y Performance siguen sin admitir estos núcleos como sustitutos universales. No hay cambios en permisos, integridad, catálogos, firmas, WATCHDOG, referencias protegidas o mecanismos de recuperación.

## Siguiente implementación concreta

1. Especificar y generar el despacho del kernel desde la entrada original: marco de excepción, selección de CPU, primer uso, referencias y retorno. No importar los offsets o el payload de la receta bloqueada.
2. Vincular las rutas NTDLL y los otros componentes modificados a entradas originales y fuentes con procedencia admitida; conservar contratos de memoria, FLAGS, progreso y recuperación.
3. Verificar cobertura de llamadas, instrucciones inline, reubicaciones y copias de setup/CAB, incluyendo los archivos fuera de este subconjunto. Resolver la política de integridad sin eludirla.
4. Comparar componentes con las identidades de referencia. Si difieren, nombrar y validar una derivada distinta; no atribuirle los certificados de la referencia clásica.
5. Sólo tras cerrar integración, preparar medios y pruebas privadas separadas de instalación, arranque 386, selección 486 y CX8 nativo. El escritorio histórico y los tiempos anteriores no sustituyen esas pruebas.

No se reenviaron recetas bloqueadas ni se distribuyen Windows, CAB, ISO, ROM, discos, RAM o herramientas de control de VM. Las fuentes y su procedencia se describen en [SOURCE-ORIGINS.json](../SOURCE-ORIGINS.json); no se asigna una licencia global a material ajeno.
