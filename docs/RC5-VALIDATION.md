# Validación de esta entrega

Fecha: 17 de diciembre de 2026. Se trabajó con archivos privados y directorios nuevos, sin iniciar una VM ni modificar referencias protegidas.

| Comprobación | Resultado |
|---|---|
| Reconstrucción privada completa | 33 archivos, 32.694.083 bytes |
| Comparación con RC5 retenido | 33 identidades coincidentes |
| Verificador independiente | 33 hashes/tamaños y 21 PE32 aceptados |
| Receta de instalación ISA | Cinco valores comprobados |
| Overlay privado | 33 sustituciones verificadas |
| SP3.CAB | 368 miembros comprobados tras reconstrucción |
| DRIVER.CAB | INPORT.SYS y SERMOUSE.SYS protegidos coincidentes |
| Pruebas públicas sintéticas | 11 aceptadas |
| Nueva ISO | No creada |
| Nuevo arranque, instalación, CPU o PIT | No ejecutados |
| Reproducción autónoma desde GitHub | Pendiente: recetas completas no publicadas |

La ISO RC5 retenida se comprobó con SHA-256 653308179752b437e1d0e61facd8e31b48c9ab9b00bcc7128cde0bdb6a599ffc. No se confunde con una ISO nueva ni con el kernel C posterior.

Las pruebas negativas públicas cubren entrada/salida alterada, rangos inválidos, referencias futuras, edición solapada, operación desconocida, receta privada ausente, ISA alterada y PE truncado. Las pruebas de reconstrucción completa requieren las recetas privadas y no se presentan como tests autónomos públicos.

Durante la preparación se corrigió el tratamiento de archivos setup comprimidos sueltos: expand -r conserva la recuperación correcta del nombre frente al tratamiento indiscriminado como CAB. Los intentos incompletos se conservaron en privado; el overlay final pasó. Esto no modifica conclusiones históricas de CPU.

No se atribuyen ciclos ahorrados, bytes reutilizables ni trampolines retirados a estos controles de construcción. Strict, Performance, RC5, C, WATCHDOG y los resultados negativos mantienen su alcance original.
