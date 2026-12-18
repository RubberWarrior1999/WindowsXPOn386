# NTOSKRNL: despacho fuente, admisión y recuperación

El generador nuevo produce un índice ligado al kernel original, una rutina x86 de búsqueda desde fuentes y mapas de estado de escritura para los auxiliares. El verificador separado comprueba el resultado sin importar el constructor. **Todavía no genera NTOSKRNL de referencia ni cierra sus contratos de ejecución en Windows.**

No se importó, tradujo ni reenvió el payload de kernel antes bloqueado. Esta etapa lee sólo el original identificado de la ISO y sus propias fuentes. Las fuentes de los tres componentes ya reconstruidos se conservan, al igual que IDE/ISA, sin CPUID, BSWAP, CX8, Strict, Performance y las referencias protegidas.

## Reproducir esta etapa

Python 3.11 o posterior. Prepara el original siguiendo [las instrucciones de la ISO](SOURCE-BUILD.md). El generador de índice necesita por separado la versión de Capstone de [requirements-kernel-source.txt](../requirements-kernel-source.txt); los modelos y pruebas públicas básicos usan la biblioteca estándar.

    python -m pip install -r requirements-kernel-source.txt
    python tools/generate_kernel_sources.py --original PRIVATE/reference-preparation/inputs/NTOSKRNL.EXE --output PRIVATE/kernel-source-work
    python tools/verify_kernel_sources.py PRIVATE/kernel-source-work --original PRIVATE/reference-preparation/inputs/NTOSKRNL.EXE

PRIVATE debe existir y la salida debe ser nueva. El original debe coincidir con tamaño 2.188.928 y SHA-256 6005a1a1db35481612ef76856a609954990f058bfc42dfa7b0d43402bf3f3dcf. Otro kernel, una entrada MP o un kernel modificado se rechazan. Los comandos no descargan medios ni modifican Windows, ISO o VM.

La salida contiene helpers, SOURCE-INDEX.json, dispatch-index.bin, source-lookup.bin/asm, SOURCE-LOOKUP.json, RECOVERY-MAPS.json, KERNEL-PLAN.json y BUNDLE.json. Es un paquete de fuentes/datos desactivado, no un kernel, un hook KiTrap06 ni una imagen instalable. Una interrupción deja INCOMPLETE.json y el verificador lo rechaza.

## Despacho generado

El índice tiene 1.061 candidatos sintácticos del original. No reutiliza el inventario operativo histórico. La generación independiente es una obligación nueva de procedencia/reproducción; esos candidatos no se suman a los resultados históricos ni se interpretan como ejecución o frecuencia.

Las claves incluyen identidad completa de imagen, RVA y hash de la instrucción. Se ordenan de manera determinista y se rechazan duplicados. Cada registro binario mide 40 bytes; la cabecera liga el conjunto al SHA-256 del original. El verificador contrasta el índice binario con los bytes originales y vuelve a enumerar los candidatos. Ambos lectores usan Capstone 5.0.7: esa dependencia compartida limita la independencia del decodificado. El escaneo lineal no prueba límites alcanzables de CFG, datos mezclados con código ni llamadas indirectas. Todos los sitios mantienen runtime_qualified=false.

La rutina source_dispatch_lookup ocupa **377 bytes** y se genera desde el ensamblador propio. Recibe una RVA y punteros a los hashes de imagen/instrucción y al índice con su longitud legible. Devuelve el puntero al candidato o cero. Comprueba magia, identidad, límites de longitud/cantidad y hash, utilizando el orden previamente verificado; no modifica operandos ni autoriza emulación. Requiere tabla/hashes legibles no fallables, una pila válida y un productor de hashes ligado a la generación efectiva de la imagen. No calcula por sí sola la identidad de una imagen Windows viva.

El catálogo declara campos HIGHLOW que afecten a cada instrucción y rechaza cualificar intersecciones no resueltas. La función pura normalize_instruction deshace esos campos en una copia, utilizando un delta de carga que debe acreditar el adaptador. En los 1.061 candidatos de este original no se encontraron campos intersectados: los controles de transformación con un campo real son fixtures sintéticos, no evidencia de un loader Windows vivo.

En un banco privado de software x86 pasaron **66 casos**, con 25 filas positivas y ocho escenarios negativos, cada uno bajo dos estados FLAGS. Se conservaron los registros distintos de EAX y los FLAGS del ABI de llamada; las únicas escrituras fueron los siete guardados propios de pila. Se usó la guarda CPU compartida y no se inició una VM. Esto no es una prueba de Am386/i486/Pentium ni de entrada real #UD, y no mide PIT o ciclos.

## Admisión condicionada y rutas nativas

El modelo de admisión es de rechazo por defecto. Exige vector/contexto admitido, inicialización CPU, identidad exacta de imagen/instrucción, límite de instrucción probado, ABI de marco ligado, codificación legal y soportada por el backend (anchura, prefijos y LOCK), snapshot original y pila no fallable. Rechaza TF/RF/VM/NT y reentrada. El límite sintáctico del índice no sustituye la prueba de límite de instrucción efectivo.

Las operaciones de memoria de los núcleos actuales exigen además CPL0 UP, generación de lease estable, memoria ordinaria residente/escribible, intervalo completo no fallable, exclusión de observadores, ausencia de alias código/pila y recuperación ligada. No se admite por esta vía una operación de memoria CPL3 o MP, ni MMIO, COW no resuelto, NMI/DMA o reentrada. Los predicados son **supuestos del modelo**, no comprobadores Windows implementados.

Se enumeraron **98.304 contextos** de la abstracción de trece predicados, dos CPL y dos cantidades de CPU, sobre las tres operaciones de memoria. Sólo los tres casos con todos los requisitos satisfechos se seleccionaron como backend del modelo. No es una prueba SMT ni una certificación de esos requisitos en Windows.

La selección nativa conserva BSWAP/XADD/CMPXCHG/INVLPG del 486 cualificado y CX8 sólo con CPUID y su capacidad CX8 acreditados. Antes de inicializar capacidades no se selecciona compatibilidad. Si ya se produjo #UD en una CPU que anuncia soporte nativo, el modelo delega la excepción: no supone que todo #UD deba emularse. CPUID y registros tienen contratos separados; INVLPG no se reemplaza automáticamente por recarga CR3.

## Recuperación: estado anterior y posterior a la publicación

Los mapas se generan sobre los cuerpos propios y se contrastan mediante enumeración independiente de sus caminos. Clasifican el estado **antes** de cada instrucción, suponiendo escrituras precisas de 32 bits:

| Estado del operando | Acción condicionada |
|---|---|
| Sin escritura | Reintentar sólo con marco original restaurado y los supuestos de lease/exclusión vigentes |
| Escritura completa | Continuar con resultado guardado; no ejecutar de nuevo la operación |
| Resultado dependiente del camino | Exigir evidencia de resultado o journal; no reintentar automáticamente |
| Mitad CX8 publicada | Sin recuperación general admitida |

Un XADD repetido después de escribir incrementa de nuevo y devuelve otro valor anterior. Se conservaron 25 contraejemplos de 32 bits. El fallo posterior a la publicación necesita un punto de continuación y resultados guardados; tratarlo como un fallo previo no es equivalente.

El mapa CMPXCHG tiene siete instrucciones alcanzables con estados de publicación distintos según éxito/fallo. El mapa CX8 tiene un punto con sólo la parte baja escrita y cuatro puntos con resultado dependiente del camino. Un fallo entre dos tiendas de 32 bits deja un valor de 64 bits parcialmente publicado. No se llama rollback general a restaurar después esa parte: observadores y reentrada requieren sus propias garantías.

Los mapas de pila son del código de llamada sintético. No son una tabla de unwind de Windows ni prueban recuperación de permisos, fallos de pila, doble fallo, interrupciones o marco KiTrap06. La condición de intervalo no fallable necesita un backend real que la mantenga. No se elimina para hacer pasar las pruebas.

Cuatro controles negativos rechazaron una falsa emisión de kernel, una promoción de runtime_qualified, el reintento de CX8 parcialmente publicado y una omisión del índice. En tres casos se actualizaron los hashes del recibo: la verificación semántica también detectó la alteración. Pasaron **94 pruebas públicas**; no se suman a las cifras CPU/PIT históricas.

## Qué sigue abierto para emitir NTOSKRNL

El kernel de referencia completo no se puede declarar reconstruido a partir de esta etapa. Faltan:

1. Adaptador propio al marco real KiTrap06/IRETD del original, incluyendo contexto CPL0/CPL3, primer fallo y retorno/delegación exactos.
2. Backend Windows de identidad/generación, permisos, residencia, COW, lease y exclusión, sin escribir ni publicar antes de admitir la operación.
3. Recuperación ligada a instrucciones reales y puntos de publicación: captura de resultados, outcome/journal cuando sea necesario y reanudación sin duplicar operaciones.
4. Inicialización CPU/HAL, primer uso y selección efectiva de rutas nativas y compatibles.
5. Selección reproducible de módulos/sitios, referencias, reubicaciones y propiedad del espacio. El índice sintáctico no cierra cobertura efectiva.
6. Composición PE y política de integridad originales, y después pruebas privadas de CPU, fallos y arranque. Una variante distinta tendrá identidad y validación propias.

build_kernel sigue rechazando emitir un archivo mientras falten esos enlaces. Windows_ABI_bound, runtime_dispatch_admitted, runtime_admission_closed, Windows_recovery_closed, strict_admitted y performance_admitted permanecen falsos. No se declara un cierre universal a partir de un banco sintético ni se reintenta el material bloqueado para suplir las fuentes faltantes.
