# Estado actual: referencia clásica

Etapa fuente de NTOSKRNL: índice independiente de 1.061 candidatos sintácticos y búsqueda x86 generada de 377 bytes, mapas de publicación y modelo de admisión por defecto negativo. Pasaron 94 pruebas públicas, 98.304 contextos del modelo y 66 casos de búsqueda en software. Los mapas conservan siete puntos ambiguos CMPXCHG y un punto de publicación parcial CX8; no se declaran recuperados por un reintento genérico. [Detalle y contratos pendientes](KERNEL-SOURCES.md). El adaptador Windows, el kernel final y las admisiones Strict/Performance siguen abiertos.

Avance de componentes: NTDLL, KSECDD y ADVAPI32 se reconstruyeron con identidad de referencia exacta desde las entradas originales. El verificador separado aceptó tres componentes históricos y cuatro perfiles de construcción por CPU. Pasaron 76 pruebas públicas. NTOSKRNL permanece pendiente; las admisiones Strict/Performance, la selección automática y la instalación permanecen abiertas. Se conservaron los contraejemplos de FLAGS/registros y las obligaciones de las entradas exportadas y permisos de NTDLL. Ver [generadores y resultados](COMPONENT-GENERATORS.md).

La base clásica es la referencia de desarrollo seleccionada en project-baseline.json. El escritorio y la barra de tareas se observaron en la copia restaurada; el kernel se identifica por SHA-256 0193419687b634126f965c1480252032469781d0a5d542e155c3f46e6d9b8552. Ver [BASELINE](BASELINE.md).

La selección y el verificador de identidad son públicos. Las opciones normales de arranque se aplicaron y leyeron de vuelta en la copia privada cerrada; falta comprobar el siguiente arranque. La reconstrucción autónoma, la comprobación del volumen y las regresiones nativas de una futura derivada conservan sus pendientes. No se promueve una distribución ni se transfieren certificados de C/RC5.

La primera [preparación pública desde fuentes y la ISO original](SOURCE-BUILD.md) verificó catorce entradas, trece auxiliares de 536 bytes y cinco valores ISA, con 63 pruebas sintéticas. Seis identidades del subconjunto de referencia coincidieron con los originales. La etapa de componentes descrita al principio de este documento añade tres construcciones de identidad; NTOSKRNL y la integración permanecen abiertos. No hay nueva prueba CPU/PIT ni ISO generada.

## Investigación histórica conservada

La publicación consolida investigación histórica. No inicia una nueva campaña ni convierte candidatos experimentales en una distribución validada.

| Referencia | Alcance |
|---|---|
| Kernel C | Referencia protegida: SHA-256 117dede47fc4c8bf99d09518a696fdce378f7df4577d667f9c8a47008eda34fe |
| Strict y Performance | Contratos independientes; mantener memoria, FLAGS, permisos, atomicidad, sincronización, excepciones y recuperación |
| RC5 | Medio histórico conservado; no incorpora automáticamente todas las optimizaciones posteriores |
| WATCHDOG | Conservar identidad, intervalo de 10.000 ms, alarmas y recuperación |
| XP486 | Contexto de comparación; sus tiempos, offsets y certificados no se transfieren a XP386 |

La sesión de investigación de diciembre de 2026 produjo 27 decisiones y una cola de investigación. Las sesiones posteriores ensayaron wrappers, rutas de DLL, PFN y drivers. El último CURRENT-STATE del laboratorio remite al checkpoint 09-pfn-layout; existen resultados posteriores de drivers en carpetas privadas de la misma sesión. No se presenta esa sesión interrumpida como una ventana completa cerrada.

Resultados concretos del banco Am386: la comparación conjunta del wrapper de 270 bytes y auxiliar CMPXCHG de 352 bytes frente a la referencia v62 midió aproximadamente 26 ciclos menos. La reducción de código del conjunto es de 80 bytes. Los bytes no están certificados como espacio reutilizable. Los epílogos de 266 y 262 bytes resultaron más lentos que el de 270 en las comparaciones correspondientes.

El candidato de auxiliar de 321 bytes pasó los controles funcionales, pero la diferencia temporal quedó por debajo del mínimo relativo del 1 % predeclarado. No se admite por ese resultado como mejora de rendimiento.

Los desvíos directos privados de CLASSPNP y MRXSMB pasaron 2.076 controles y 144 intervalos PIT en Am386, con aproximadamente nueve ciclos menos. El control nativo i486DX2 pasó 2.048 casos; las series N=512 resolvieron unos 3,06 ciclos. Son transferencias retiradas experimentalmente en RAM. Los puentes originales siguen protegidos y no se certifica espacio recuperado.

Los nuevos bancos PFN midieron tramos de referencia y lista por separado: no determinan el coste completo de una API MDL. La etapa de recuperación real #PF de los drivers falló durante su preparación de ensamblado; no existe una prueba CPU aceptada de esa etapa.

Los tiempos anteriores pertenecen a perfiles concretos de 86Box. No son mediciones de silicio físico ni una ganancia global de Windows. Los ahorros de alternativas excluyentes no se suman. Las solicitudes de despacho no equivalen a operaciones completadas.

Las propuestas generales de bit de puntero SList, locks independientes por DLL, sustitución indiscriminada XADD por INC/DEC y auxiliar universal CX8 de 29 bytes mantienen sus contraejemplos y rechazos. Los modelos y bancos no autorizan cambios en DLL instaladas.

Consultar los informes históricos y el resumen revisado (referencia conservada en el laboratorio privado). La publicación no vuelve a ejecutar ni recertifica los experimentos.
