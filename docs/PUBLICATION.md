# Alcance público y privado

Se publican constructores nuevos de transformación de archivos, verificadores independientes, pruebas sintéticas, la receta ISA previamente permitida y los identificadores estrictamente necesarios de entradas/salidas RC5. El mapa de instalación identifica rutas del medio, no rutas personales del laboratorio.

El constructor de componentes no controla VM ni lee memoria de invitados. El constructor de medios invoca únicamente las herramientas de archivos makecab.exe y expand.exe sobre datos privados seleccionados; no modifica discos instalados ni el registro del anfitrión.

La revisión automática rechazó la publicación de una receta de kernel de aproximadamente 6 MB por contener grandes segmentos literales considerados contenido propietario derivado. Esa acción no se reintentó; la receta no se fragmentó, renombró ni convirtió para publicarla. Por prudencia, el conjunto completo de recetas binarias se conserva privado. Los constructores públicos admiten su ubicación privada explícita, y el README declara que falta esa dependencia.

También permanecen fuera las herramientas internas previamente rechazadas, los controladores de VM, Windows completo, medios, discos, ROM, RAM, capturas, perfiles, certificados, trazas, manifiestos operativos y bloques de recuperación. No se incorpora automáticamente código externo ni material de otros proyectos.

El catálogo nuevo limita su alcance a 33 artefactos necesarios; no es el inventario histórico del laboratorio. Los hashes públicos no proporcionan contenido ni conceden derechos de redistribución.

No se asigna una licencia global nueva. La referencia GPL de 86Box no licencia todo este repositorio. Véase [NOTICE](../NOTICE.md).

Esta entrega publica lo permitido y deja explícito el bloqueo pendiente. No se declara una reproducción pública completa ni se promueven modificaciones a producción.

## Selección de la referencia clásica

La [etapa fuente de NTOSKRNL](KERNEL-SOURCES.md) publica código nuevo de índice, búsqueda y modelos de contrato. Los índices se regeneran localmente desde el original privado. No se publican inventarios operativos históricos, el payload rechazado, imágenes, trazas o herramientas de control de VM. El índice sintáctico permanece desactivado para ejecución.

La entrega posterior de [generadores de componentes](COMPONENT-GENERATORS.md) publica fuentes independientes y metadatos mínimos para construir tres componentes desde la entrada Windows privada del usuario. Las funciones y recursos originales se leen de esa entrada al construir, no se incluyen en el repositorio. No se importa ni convierte el payload de kernel antes rechazado. NTOSKRNL permanece pendiente y no se emite un kernel parcial.

Se publica el selector de la referencia clásica, un subconjunto de diez identidades necesarias para reconocerla, un verificador nuevo que sólo lee archivos locales y pruebas sintéticas. No se exportan binarios, recetas completas, perfiles de VM, certificados privados ni generadores internos previamente bloqueados. El cambio de base no concede derechos sobre esas dependencias ni resuelve la reproducción pública autónoma.

## Preparación desde fuentes originales

Se añaden fuentes propias de generación de bancos sintéticos, lectura verificada de la ISO original, inserción IDE/ISA y verificación independiente. Estas fuentes proceden de una preparación separada nunca enviada a GitHub; no son una conversión de la receta bloqueada ni un controlador operativo del laboratorio. Se excluyeron los generadores de desvíos KSECDD y activación de parches PE de aquella preparación. Véanse [procedencia](../SOURCE-ORIGINS.json) y [límites y reproducción de esta etapa](SOURCE-BUILD.md). Las transformaciones completas de la referencia clásica y su integración siguen pendientes.
