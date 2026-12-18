# Base de desarrollo: referencia clásica

La [reconstrucción de componentes desde fuentes](COMPONENT-GENERATORS.md) ya reproduce tres identidades históricas. También documenta obligaciones concretas de la NTDLL de referencia: sección de auxiliares sin permiso de ejecución declarado y relleno de bloques que alcanza entradas exportadas. La evidencia de escritorio no cierra esas obligaciones ni admite una nueva instalación. El kernel y la selección automática siguen pendientes.

El usuario seleccionó la referencia clásica como base de Windows XP para 386 después de recuperar la instalación histórica y observar nuevamente su escritorio. La selección pública está en project-baseline.json, y tools/verify_baseline.py la consume por defecto.

## Identidad y evidencia

El kernel de referencia tiene SHA-256 **0193419687b634126f965c1480252032469781d0a5d542e155c3f46e6d9b8552**. Los diez componentes declarados en patches/reference/reference.json se identificaron leyendo el respaldo inmutable; no se exportaron sus bytes.

La restauración privada se verificó por contenido antes del arranque. En la comparación del 18 de diciembre de 2026 se observaron pantalla SOS, puntero, Windows is starting up, Welcome, Bliss y finalmente barra de tareas y papelera. La llegada al escritorio fue comunicada por el usuario y observada en la interfaz. No se ha certificado todavía la respuesta de Inicio en esta repetición.

El perfil observado usó Intel 386DX a 40 MHz, 64 MiB, EXP4349, ET4000/W32 y 86Box 5.2. Es evidencia de ese entorno emulado; no de hardware físico ni de una instalación nueva desde una ISO.

La prueba privada de C llegó a Userinit y Explorer, pero no mostró un escritorio aceptado antes de su límite de 1001 segundos. Es un resultado acotado: no demuestra un bloqueo permanente de C ni identifica una causa por sí solo. Las diferencias de CPU, emulador, kernel, prioridad y carga del anfitrión impiden convertir estos arranques en una comparación temporal controlada.

## Qué significa usar la referencia clásica como base

- Las futuras correcciones deben partir de la identidad de referencia, justificar cada cambio y conservar la referencia original para regresiones.
- IDE/ISA, funcionamiento sin CPUID, BSWAP y CX8 siguen siendo líneas esenciales del proyecto. Sus documentos públicos se conservan.
- C, Strict, Performance y RC5 permanecen separados. Sus resultados y negativos no se borran ni se trasladan automáticamente a la referencia clásica.
- Las rutas nativas de BSWAP/XADD/CMPXCHG en 486 y CX8 en Pentium con capacidad acreditada deben conservarse y validarse al integrar futuras mejoras. El escritorio 386 de la referencia clásica no certifica por sí solo los selectores y regresiones posteriores.
- La política de memoria, FLAGS, atomicidad, sincronización, excepciones y recuperación no se reduce por escoger esta base.

## Arranque y volumen

La imagen histórica traía /sos y /bootlog, además de /fastdetect /execute /basevideo. No traía /noguiboot. Con la VM cerrada se aplicó a la copia privada la entrada /fastdetect /execute /basevideo, con lectura posterior y reversión compacta verificadas. El siguiente arranque con esas opciones todavía no se ha probado. La selección pública de la referencia clásica no incorpora las opciones de diagnóstico a una distribución nueva.

El respaldo y la auditoría de la copia cerrada conservan un volumen marcado como no cerrado limpiamente y 99 clústeres asignados que el análisis estático no vinculó con archivos. Las copias FAT coinciden y no se detectaron cadenas compartidas entre archivos. El cierre del proceso del emulador no acredita un apagado limpio del sistema invitado. Esa identidad histórica no es un certificado de salud del volumen. La validación apropiada sigue pendiente; no se desactiva autochk ni se limpia manualmente el indicador para ocultar una comprobación.

## Material público y reproducción

El catálogo contiene sólo identidades de un subconjunto de referencia, no el conjunto completo de entradas, un inventario privado, certificados operativos o una receta binaria. El verificador comprueba esas identidades en archivos que el usuario proporciona; no genera archivos Windows ni demuestra contratos de ejecución.

La reconstrucción pública autónoma de la referencia clásica sigue pendiente. Sus dependencias heredadas y el contenido de los generadores necesitan revisión y una implementación publicable. No se reutiliza ni se reenvía el kernel o las recetas completas antes bloqueadas, tampoco cambiándoles el nombre o el formato. La documentación RC5 y sus herramientas permanecen como un flujo histórico independiente.

La nueva [preparación desde fuentes](SOURCE-BUILD.md) trabaja con la ISO original y no importa esas recetas. Genera bancos sintéticos y la inserción IDE/ISA; el verificador separado conserva abierta la integración. La comparación por identidad del subconjunto encuentra seis originales iguales a la referencia clásica y cuatro componentes que necesitan transformación.
