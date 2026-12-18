# Compatibilidad sin CPUID

No disponer de CPUID, pertenecer a una familia concreta y carecer de CX8 son condiciones diferentes. La investigación conserva selectores, rutas heredadas, pruebas de entrada #UD y recuperación sin atribuir a todas las CPU las mismas prestaciones.

## Selección documentada en v4.1

La revisión CPU-gated v4.1 (referencia conservada en el laboratorio privado) comprueba si EFLAGS.ID puede cambiar y restaura su valor. Si no cambia, no ejecuta CPUID y conserva la ruta heredada. Si CPUID existe pero no anuncia hoja 1, utiliza también esa ruta conservadora. Ambos casos representan familia desconocida; no identifican con certeza una familia 4.

Cuando existe hoja 1, el selector calcula la familia base y, para base 15, la extendida. En esa revisión, familia <=4 selecciona compatibilidad y >=5 las rutas nativas. La propia documentación advierte que una familia >=5 sin CX8 no recibe emulación de esa variante: **familia no garantiza una prestación**.

Se documenta preservación de registros, ESP y EFLAGS en los selectores. Se ejecutan en cada entrada afectada, sin caché compartida. Su coste de detección repetida no quedó medido en esa revisión.

## Pruebas y límites

Los 7.544 casos offline de la revisión incluyen selector, operaciones completas, funciones y reintentos del kernel, marcos de #UD/IRETD y la regresión de ESI. Son ensayos de componentes con premisas explícitas, no un arranque nuevo de Windows.

El verificador CPUID (referencia conservada en el laboratorio privado) conserva el recorrido por la entrada #UD real del binario, salida común e IRETD, con marcos suministrados y ProbeForRead modelado. La devolución de hojas sintéticas no se presenta como equivalencia universal de CPUID para cualquier aplicación.

Las investigaciones posteriores de XP386 enlazan el orden de inicialización NT/HAL con el primer uso de rutas. En la observación del laboratorio se registró el parche de CPUID del HAL y su fetch posterior en el modelo Am386. La identidad de ventanas de código y la cronología observada no sustituyen una prueba integral de arranque o de todos los usos indirectos.

## Evitar extrapolaciones

Un Cyrix 486DLC/DRx2 no se clasifica automáticamente como un 80386 por compartir un contexto de placa o bus. La presencia de instrucciones nativas, los resultados de 386 y los de 486 se estudian por separado. Mantener también independientes kernel UP, MP y modo usuario.

Puntos de entrada:
- LEEME v4.1 (referencia conservada en el laboratorio privado).
- Constructor de familia (fuente privada).
- Pruebas de familia (fuente privada).
- Informe sobre NT/HAL (referencia conservada en el laboratorio privado).
