# Reproducción por referencia

Para NTOSKRNL se añadió un [generador fuente de índice, búsqueda y mapas de recuperación](KERNEL-SOURCES.md), con verificador independiente. Es una etapa reproducible desde el original; no sustituye el kernel pendiente ni habilita una construcción completa de la referencia clásica.

Avance posterior: los [generadores de componentes](COMPONENT-GENERATORS.md) reconstruyen tres archivos históricos exactos (NTDLL, KSECDD y ADVAPI32) desde las entradas originales, con verificador separado. NTOSKRNL y la composición completa siguen abiertos. Los comandos siguientes de preparación y RC5 conservan su alcance original.

## Base seleccionada: referencia clásica

project-baseline.json selecciona la referencia clásica y enlaza patches/reference/reference.json. Con Python 3.11 o posterior:

    python tools/verify_baseline.py PRIVATE/reference-components

La carpeta privada debe contener los diez nombres del catálogo. Todos sus tamaños y SHA-256 deben coincidir; el verificador lee por bloques y rechaza sustituciones, faltantes y catálogos contradictorios. No escribe archivos ni entra en Windows. La coincidencia sólo identifica ese subconjunto; no certifica una instalación ni constituye una reconstrucción de la referencia clásica.

No hay un generador público completo de la referencia clásica en esta entrega. Se mantienen las dependencias privadas y las limitaciones de publicación. Véase [BASELINE](BASELINE.md). Los medios y componentes Windows siguen siendo entradas privadas legítimas.

Sí hay una [preparación desde fuentes propias y la ISO original](SOURCE-BUILD.md), con catorce entradas, trece auxiliares, inserción IDE/ISA y verificador independiente. No necesita las recetas privadas para esta etapa. Sus salidas no constituyen el kernel de referencia ni una ISO arrancable. El documento detalla los comandos, contratos y las cuatro transformaciones abiertas del subconjunto de referencia.

## Flujo histórico independiente: RC5

Los comandos siguientes siguen produciendo o verificando RC5. No toman la referencia clásica por cambiar el selector y no deben presentarse como una construcción de la base nueva.

## Estado comprobado

El paquete privado completo reconstruyó 33 archivos idénticos a las referencias RC5 retenidas. Se comprobaron los 21 PE32 y las cinco entradas ISA. La preparación del overlay verificó 33 sustituciones, los 368 miembros de SP3.CAB y los dos drivers de ratón protegidos en DRIVER.CAB.

**El repositorio público solo no basta para reconstruir el parche.** La receta completa del kernel no se publicó: la revisión automática consideró que exponía grandes segmentos propietarios derivados. No se reintentó, fragmentó ni convirtió para publicarla. Las demás recetas completas también se mantienen en el paquete privado, separadas del código público. No se afirma que los hashes permitan recuperarlas.

## Qué puedes ejecutar desde el repositorio

Se necesita Python 3.11 o posterior. Las pruebas y la construcción de componentes utilizan la biblioteca estándar.

    python -m unittest discover -s tests -v
    python tools/check_sources.py
    python tools/isa_ide.py

El último comando imprime el fragmento AddReg de cinco valores; no instala un INF ni modifica el registro anfitrión. La prueba pública incluye un cambio deliberado de LegacyDetection y comprueba que se rechaza.

El verificador de salida funciona si ya dispones del conjunto RC5 exacto:

    python tools/verify_rc5.py PRIVATE/rc5

Comprueba tamaños, hashes, checksums y límites de secciones de 21 PE32. No importa el constructor y no demuestra por sí solo atomicidad, recuperación o compatibilidad de ejecución.

## Construcción cuando se dispone de las recetas privadas

Son necesarias dos entradas diferentes: archivos Windows expandidos legítimos, y las recetas de transformación no distribuidas. El catálogo público identifica ambas por SHA-256. No sustituyas una receta ausente por un archivo vacío ni omitas los checks.

Coloca las entradas con los nombres de [RC5-INPUTS.md](RC5-INPUTS.md) en PRIVATE/inputs. Tres archivos son generados y no requieren entrada. Coloca las recetas completas en PRIVATE/recipes. Crea primero la carpeta padre work; la salida debe ser nueva.

    python tools/build_rc5.py --inputs PRIVATE/inputs --recipes PRIVATE/recipes --output work/rc5 --plan
    python tools/build_rc5.py --inputs PRIVATE/inputs --recipes PRIVATE/recipes --output work/rc5
    python tools/verify_rc5.py work/rc5
    python tools/isa_ide.py --verify work/rc5/HIVESYS.INF

Sin las recetas, el constructor falla explícitamente; no produce una reconstrucción parcial presentada como válida. Con ellas, --plan reconstruye y verifica en memoria. El recibo BUILD-VERIFIED.json se escribe al terminar una construcción completa.

Estas entradas pertenecen a la edición histórica estudiada. Algunas ya estaban modificadas antes de XP386. **No se afirma construcción directa desde cualquier CD de Microsoft XP SP3**, otros idiomas, revisiones ni un NTKRNLMP MP normal. Los dos nombres del kernel RC5 son alias del mismo kernel UP, no soporte MP.

Para extraer archivos de tus propios CAB, usa expand.exe -F:NOMBRE archivo.cab carpeta-privada. Para archivos comprimidos sueltos usa expand.exe -r archivo.dl_ carpeta-privada. Compara siempre el hash expandido con la tabla. No se descargan medios automáticamente.

## Preparar medios privados

Tras obtener y verificar los componentes, el constructor opcional usa Windows makecab.exe, expand.exe y pycdlib de [requirements-media.txt](../requirements-media.txt).

    python -m pip install -r requirements-media.txt
    python tools/build_media.py --base-iso "PRIVATE/base.iso" --components work/rc5 --output work/overlay --plan
    python tools/build_media.py --base-iso "PRIVATE/base.iso" --components work/rc5 --output work/overlay

Solo se aceptan las dos ISO base identificadas en [media-layout.json](../patches/rc5/media-layout.json). No se distribuyen aquí. El overlay conserva rutas, comprueba compresión/expansión y todos los miembros de SP3.CAB. Cambiar únicamente el kernel suelto deja copias antiguas en los CAB. No basta con renombrar DLL a DL_. Los kernels comprimidos de arranque antiguos se retiran según el mapa.

El overlay no es una ISO arrancable. La opción --iso PRIVATE/XP386-RC5-rebuilt.iso escribe una imagen nueva; esa rama **no se ejecutó en esta entrega**. Incluye comparaciones de archivos sin cambios, alias y El Torito, pero sigue pendiente de validación. No se promete identidad con el contenedor ISO histórico: fechas CAB y disposición ISO pueden variar.

La instalación limpia, el arranque 386 y los requisitos del cargador/disquete GRUB 386 histórico necesitan validación separada. No se proporcionan ni se certifican nuevos cargadores. No reemplaces archivos de un Windows en ejecución.

## Restauración y siguiente obligación

Las entradas se leen y las salidas se escriben en carpetas nuevas. Para regresar, conserva y vuelve a seleccionar los originales en tu entorno privado. No necesitas regenerar ISO intermedias eliminadas.

El pendiente para una reproducción pública autónoma es disponer de una implementación y especificación redistribuibles que reemplacen la dependencia privada, con su validación independiente. Publicar una receta bloqueada mediante otro formato no resuelve ese pendiente y no se ha hecho.

Mantén fuera de Git PRIVATE, work, Windows, CAB, ISO, discos, ROM, RAM, configuraciones de VM, certificados y registros.
