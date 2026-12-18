# Crear la ISO de Windows XP para 386

Este perfil reproduce el CD usado para iniciar Setup en un 386DX emulado con 64 MiB, disco IDE y una sola CPU. Requiere dos entradas locales. El generador público de NTOSKRNL de referencia sigue pendiente.

| Entrada | Tamaño en bytes | SHA-256 |
|---|---:|---|
| ISO inglesa de referencia X14-73974. Otros CD Professional SP3 x86 se evalúan por componentes | 617754624 (referencia) | fd8c8d42c1581e8767217fe800bfc0d5649c0ad20d754c927d6c763e446d1927 (referencia) |
| NTOSKRNL.EXE de referencia, aportado por el usuario | 11374848 | 0193419687b634126f965c1480252032469781d0a5d542e155c3f46e6d9b8552 |

## Desde la app

En Windows, descarga el repositorio completo, extráelo y abre PowerShell en su raíz. Necesitas Python 3.11 o posterior con Tk, MakeCab y Expand de Windows, y la biblioteca de lectura de ISO. Para instalar la dependencia e iniciar la app ejecuta:

~~~powershell
python -m pip install -r requirements-source-media.txt
python WindowsXPOn386.pyw
~~~

La app se abre en inglés. En **Language**, selecciona **Español**. Puedes cambiar de idioma durante una operación y conservar los archivos seleccionados.

Elige la ISO original, tu copia legítima del kernel de referencia y un nombre nuevo para la salida. **Crear ISO** se habilita después del análisis. La app reconoce Home y mantiene este perfil reservado a Professional SP3 x86. Guarda la ISO junto a su recibo `.iso.build.json`. Si los trasladas, lleva ambos. **Comprobar ISO existente** compara el SHA-256 con el recibo local. La ISO histórica también puede verificarse por su hash conocido.

## Medios de otros idiomas y canales

Puedes seleccionar un CD español, retail, OEM o por volumen. La app lee las marcas de edición y TXTSETUP.SIF. Comprueba SETUPLDR, NTOSKRNL, NTDLL, KSECDD y ADVAPI32 y las copias que usará Setup. Abre los archivos comprimidos antes de identificarlos. Comprueba la segunda ruta de NTDLL y el kernel de SP3.CAB. Aplica los cinco valores de IDE/ISA al HIVESYS.INF del medio y conserva su codificación.

Para las traducciones admite cambios en los datos de mensajes y versión y en sus identificadores de idioma cuando conservan la distribución conocida de los recursos PE. El código, las posiciones, los tamaños y el resto de los datos deben coincidir con la referencia por componente. Un kernel de origen con estos recursos traducidos aporta sus propios mensajes y versión a la copia de referencia. La app indica el archivo afectado si encuentra otra revisión, otros tamaños de recursos o una distribución incompatible. Una traducción con código recompilado requiere estudiar esa revisión. No se dispone todavía de un CD comercial español para validar su instalación.

El constructor conserva un árbol primario ISO9660 con catálogo El Torito y espacio en el directorio I386 para añadir el kernel. Los medios con Joliet, UDF, Rock Ridge o una distribución de directorio incompatible requieren otro procedimiento de creación. Al finalizar, relee los archivos modificados y compara el contenido y la ubicación de todos los demás archivos con los del original. El recibo detecta cambios respecto de la construcción local; guárdalo con la ISO.

## Desde PowerShell

~~~powershell
python tools/build_setup_iso.py --inspect "C:\medios\xp-original.iso"
python tools/build_setup_iso.py --iso "C:\medios\xp-original.iso" --kernel "C:\privado\NTOSKRNL.EXE" --output "C:\medios\windows-xp-386.iso"
python tools/build_setup_iso.py --verify "C:\medios\windows-xp-386.iso"
Get-FileHash -Algorithm SHA256 "C:\medios\windows-xp-386.iso"
~~~

Usa una carpeta existente con el tamaño de la ISO original más 36 GiB libres al iniciar. El cálculo incluye la reserva de 35 GiB y los archivos temporales. El constructor entrega la ISO después de leerla y verificarla completa. Conserva cualquier destino existente. Utiliza MakeCab y Expand de System32. El ensayo de referencia usó MakeCab 5.00, Python 3.14 y pycdlib 1.21.0.

## Resultado del CD inglés X14-73974

| Archivo generado | Tamaño en bytes | SHA-256 |
|---|---:|---|
| ISO de Windows XP para 386 | 652388352 | 9bdd009547675d2b61719e406df511b9f0e473daab9d006a3bbb551fbf465e16 |
| SETUPLDR.BIN dentro de la ISO | 260288 | c0618c9ae5d8775f3e73c7f66b7b358066686aee026df533a1535e091f7d3286 |

El constructor conserva el diseño del CD de origen, su área de arranque y los sectores de datos existentes. El selector de SETUPLDR usa los detectores de hardware originales y dirige las dos peticiones de archivo del kernel al nombre interno del kernel compatible cuando detecta el 386. Se regeneran NTDLL, KSECDD, ADVAPI32 y los cinco valores IDE/ISA del hive. Se actualizan ambos nombres de NTDLL en el directorio del CD, la copia comprimida del kernel UP y el miembro correspondiente de SP3.CAB. Se reexpanden los tres CAB y se verifica la identidad de sus miembros. Los metadatos de fecha, hora y atributos de los miembros se fijan antes de comprobar el hash final.

La prueba del CD en el 386 usó un disquete de arranque auxiliar para encadenar SETUPLDR desde el CD. Se observó ejecución del kernel de referencia, se llegó al acuerdo de licencia y Setup comenzó la copia al disco IDE tras un formateo rápido FAT. La validación hasta el escritorio con esta instalación y el arranque directo mediante BIOS de CD quedan pendientes. El escritorio observado con el disco histórico corresponde a otra prueba. Este perfil de instalación es para un 386 monoprocesador. Los perfiles nativos completos de instalación de 486 y Pentium requieren sus propias pruebas.

En el ensayo histórico, la app y la CLI reprodujeron la imagen utilizada en la VM en directorios diferentes. El hash de la tabla identifica esa salida concreta. Cada variante genera su propio hash y recibo. El reconocimiento de Home se comprobó con una imagen sintética.

Con el análisis por componentes se reprodujo la misma ISO inglesa. También se construyó una variante de prueba que identificaba el idioma como Español, cambiaba el INF y conservaba identificadores de idioma modificados en SETUPLDR y NTDLL. Se comprobó que un cambio de código en SETUPLDR impide construir y que un cambio posterior en la ISO invalida el recibo. Una prueba independiente de NTDLL conservó el texto modificado de un mensaje y detectó una alteración del código. Estas pruebas usan componentes del CD inglés con cambios controlados.

El código de identificación de edición procede de Windows XP para 386 ISO Builder 1.1. La aplicación original se inspiró en el flujo de Win9xOn386 y Win7on486 de Bob Pony. La licencia de ese código se conserva en [ISO-Builder-MIT.txt](../LICENSES/ISO-Builder-MIT.txt).
