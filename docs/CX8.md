# CX8, SList e Interlocked

CMPXCHG escalar y CMPXCHG8B tienen contratos diferentes. La comparación escalar devuelve FLAGS de resta; CX8 opera sobre dos DWORD con sus registros de comparación y propuesta. No se usa una prueba de una operación como certificado de la otra.

## Material conservado

- Informe histórico XP486 (referencia conservada en el laboratorio privado).
- Backend CX8 de v4 (fuente privada) y verificador (fuente privada).
- Pruebas offline de trap (referencia conservada en el laboratorio privado).
- Pruebas SList (fuente privada).
- Modo usuario: evaluación del laboratorio (fuente privada).
- Contratos y bancos pendientes (referencia conservada en el laboratorio privado).
- Resultados revisados resumidos en [STATUS](STATUS.md).

La revisión v4.1 conserva 43 sitios de usuario de su propio conjunto y siete funciones corregidas del kernel. Esas cifras no se transfieren a otros NTDLL, inventarios o campañas posteriores.

En la edición y ventanas de XP386 estudiadas posteriormente, los dos PC de NTDLL concentraron 7.273.128 de 7.273.208 muestras CX8 almacenadas. Hay otros consumidores y límites de cobertura. Esa concentración no demuestra que NTDLL contenga todos los usos ni que cada solicitud observada haya completado una operación.

## Contratos y resultados negativos

La referencia de 53 bytes, el candidato de 42 y el auxiliar de 29 se evalúan por separado. Se conserva el rechazo del auxiliar de 29 como reemplazo universal. La reducción 53→42 no tuvo una ventaja temporal admisible en el PIT histórico citado. Un resultado condicionado de un llamador no admite el auxiliar como implementación general.

Mantener las obligaciones de resultados, FLAGS, IF, atomicidad, orden, vida útil de operandos, reentrada, excepciones y puntos de reanudación. CLI no constituye por sí solo una exclusión MP ni resuelve todos los observadores. Tampoco se presupone que la referencia heredada cierre universalmente esas obligaciones.

Para SList se preservan Next, Depth, Sequence, la identidad y generación de los nodos y el riesgo ABA. La atomicidad de un bit mediante LOCK BTS, disponible en 386, no hace atómica la publicación de toda la cabecera. Un bit de puntero usado como spinlock cambia la representación observada y el progreso.

Las tablas de spinlocks independientes por DLL mantienen el contraejemplo de sincronización entre módulos y procesos. Alias, COW, permisos y recuperación siguen siendo obligaciones. Sleep(0) en XP no garantiza que ejecute el propietario de menor prioridad.

## Costes comparables

Separar selección, puerta fría/caliente, auxiliar, #UD, reintento, competencia, espera y operación completada. Los ciclos del modelo Am386 y del i486DX2 no se extrapolan entre CPU. No sumar ahorros de alternativas excluyentes ni multiplicar un PIT por solicitudes históricas de otra cohorte.

Los bancos y modelos privados no autorizan reescribir las DLL instaladas ni promover un nuevo kernel. Strict y Performance mantienen sus garantías.
