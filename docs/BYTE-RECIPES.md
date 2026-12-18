# Interfaz de recetas privadas

El constructor público interpreta xp386-byte-recipe-1. Las recetas completas no se distribuyen: véase [el bloqueo de publicación](PUBLICATION.md).

| Operación | Significado |
|---|---|
| source, offset, count | Copiar la entrada inmutable |
| hex, texto hexadecimal | Emitir los bytes especificados |
| fill, byte, count | Repetir un byte |
| prior, offset, count | Copiar salida ya emitida |
| template, offset, count, edits | Copiar salida previa y aplicar cambios relativos ordenados |

Los offsets son de archivo. Las referencias a salida previa deben estar completamente emitidas. No se evalúa código ni se ejecutan instrucciones en el anfitrión. El constructor limita tamaños y comprueba la identidad completa de entrada y salida.

alias reutiliza una salida anterior comprobada; RC5 lo usa para sus nombres de kernel UP. Los archivos generados usan una entrada vacía. Los archivos sin cambios también se verifican.

El catálogo fija el SHA-256 de cada receta privada. No es una fuente para reconstruir su contenido. La representación permite una reconstrucción privada exacta, pero no equivale a publicar los generadores históricos de ensamblador.
