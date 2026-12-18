# Núcleos de Setup en XP Professional SP3 x86 VL

El CD inglés X14-73974 ofrece dos imágenes de kernel. En la sección SpecialFiles de TXTSETUP.SIF, Uniprocessor selecciona NTOSKRNL.EXE y Multiprocessor selecciona NTKRNLMP.EXE con nombre de destino NTOSKRNL.EXE. Por ello el nombre final en System32, por sí solo, no identifica el origen.

| Momento | Evidencia | Resultado |
|---|---|---|
| Inicio del CD original en un Intel 386DX-40 emulado | Una VM con 64 MiB, CD ATAPI original, disquete de arranque propio y ningún disco duro llegó a la inspección de hardware. | A los 28,5 s Setup pidió un 80486 o posterior. El último mensaje persistió hasta el cierre del control a los 140,8 s. El control no llegó a instalar. |
| Selección en el cargador original | Dos ejecuciones aisladas de los bloques de selección y preparación de llamada de SETUPLDR.BIN, con estado de entrada suministrado. | Para el selector 0 se pasó la ruta I386/NTKRNLMP.EXE al cargador de imágenes y para 1, I386/NTOSKRNL.EXE. El banco se detuvo en la entrada a la función de carga. |
| Ensayo histórico RC1 | La memoria conservada contenía la ruta I386/NTKRNLMP.EXE. Las dos lecturas de memoria del ensayo diferían. | La cadena corrobora una petición de nombre en RC1. Por sí sola no certifica una lectura completa del archivo, ni la selección del CD original en el 386. |
| Copia al disco en la instalación histórica | SETUPAPI.LOG registró extracciones desde Driver Cache/i386/sp3.cab. | Tanto ntkrnlmp.exe como ntoskrnl.exe tuvieron como destino System32/ntoskrnl.exe en eventos distintos. También hubo restauraciones posteriores. |
| Contenido del medio original | Expansión separada de I386/NTOSKRNL.EX_, I386/NTKRNLMP.EX_ y de los dos miembros de I386/SP3.CAB. | Cada pareja coincide byte por byte. Un hash de destino distingue UP de MP, pero no el contenedor que suministró esos mismos bytes. |

El mensaje de CPU aparece como recurso 0x236d en SETUPLDR.BIN. En el código original, la inicialización consulta si el procesador es un 386 y toma esa rama antes de la selección de kernel examinada. Para llegar al escritorio desde cero se necesita compatibilidad del cargador durante esta etapa y un kernel capaz de continuar la inicialización. El escritorio de una imagen ya instalada corresponde a otro recorrido.

## Construir los objetos de enlace

En Windows con Python 3.11 o posterior, desde la raíz del repositorio:

```powershell
python -m pip install -r requirements-source-media.txt -r requirements-kernel-source.txt
python tools/build_kernel_lookup_object.py --iso "C:\medios\xp-sp3.iso" --out "PRIVATE\kernel-setup"
```

Usa una carpeta nueva. El constructor contrasta las identidades del medio y de las cuatro entradas de kernel y ejecuta el verificador del conjunto UP. Genera dos objetos COFF i386, cuyos símbolos pueden convivir en el mismo enlace.

| Objeto | Contenido | SHA-256 del objeto |
|---|---|---|
| lookup.obj | Función de búsqueda de 377 bytes y tabla de 1.061 candidatos UP | 5661e3e3810bf04dbc6e8b949cf175189611ae385abaf10a26b06f263b70b989 |
| setup-mp-index.obj | Tabla distinta con 988 candidatos MP cuyas instrucciones no se solapan con una reubicación | a1cbb2b97663b59c5f877fa04cda885a429ad7b36c612c26e1dea2088b16cb58 |

El informe RESULT.json identifica el ejecutable original asociado a cada tabla. Las dos tablas usan criterios distintos respecto a las reubicaciones, por lo que sus recuentos no miden una diferencia de rendimiento. El índice MP sirve para reconocer candidatos del ejecutable que Setup puede solicitar incluso en una investigación sobre un solo procesador. Su uso como referencia no califica operaciones multiprocesador.

En el laboratorio se enlazaron ambos objetos con GNU ld i386. La búsqueda enlazada se ejercitó con tres coincidencias de la tabla UP y tres rechazos. También se cotejaron las 988 entradas MP enlazadas con sus instrucciones en el PE original y con las reubicaciones HIGHLOW. El código usa la convención de registros de bundle/SOURCE-LOOKUP.json y devuelve una coincidencia sintáctica. Siguen pendientes el despacho efectivo, la recuperación y la integración con el cargador y el kernel. Ninguno de los objetos es una imagen de Windows ni una ISO arrancable.
