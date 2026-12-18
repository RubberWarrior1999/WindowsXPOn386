"""Desktop presentation strings. Disc metadata and system diagnostics retain their source text."""
SPANISH = {
    'Windows XP on 386 · ISO Builder': 'Windows XP para 386 · Creador de ISO',
    'Build a Windows XP ISO for 386': 'Crear ISO de Windows XP para 386',
    'Language': 'Idioma',
    'Original ISO': 'ISO original',
    'Reference kernel (NTOSKRNL.EXE)': 'Kernel de referencia (NTOSKRNL.EXE)',
    'New output ISO': 'ISO de salida nueva',
    'Browse…': 'Elegir…',
    'Windows kernel': 'Kernel de Windows',
    'ISO image': 'Imagen ISO',
    'Select the original ISO': 'Selecciona la ISO original',
    'Select the reference kernel': 'Selecciona el kernel de referencia',
    'Save the new ISO': 'Guardar la ISO nueva',
    'Select an ISO to verify': 'Selecciona una ISO para comprobar',
    'Verify existing ISO…': 'Comprobar ISO existente…',
    'Build ISO': 'Crear ISO',
    'Select an original XP SP3 x86 disc image.': 'Selecciona una ISO original de XP SP3 x86.',
    'Identifying the edition…': 'Identificando la edición…',
    'Compatible components': 'Componentes compatibles',
    'Ready': 'Listo',
    'Verifying…': 'Comprobando…',
    'Building…': 'Creando la ISO…',
    'ISO verified.': 'ISO verificada.',
    'See the log for details.': 'Consulta el registro para más detalles.',
    'Operation in progress': 'Operación en curso',
    'Please wait for the operation to finish.': 'Espera a que termine la operación.',
}

# The existing builder emits Spanish messages. Translate at the desktop boundary
# so changing the UI language never changes a command, path, or build receipt.
ENGLISH_MESSAGES = {
    'La construcción necesita Windows con MakeCab y Expand.': 'Building requires Windows with MakeCab and Expand.',
    'Elige una ISO nueva en una carpeta existente.': 'Choose a new ISO filename in an existing folder.',
    'Espacio insuficiente para la salida, los CAB y la reserva de 35 GiB.': 'Insufficient space for the output, CAB files, and 35 GiB reserve.',
    'NTOSKRNL de referencia: tamaño incorrecto': 'Reference NTOSKRNL: incorrect size',
    'NTOSKRNL de referencia: SHA-256 incorrecto': 'Reference NTOSKRNL: incorrect SHA-256',
    'Verificando los componentes de XP Professional SP3 x86…': 'Checking XP Professional SP3 x86 components…',
    'Preparando y comprobando los tres CAB de Setup…': 'Preparing and checking the three Setup cabinets…',
    'Escribiendo el CD y releyendo sus archivos…': 'Writing the disc and verifying its files…',
    'El original cambió durante la construcción': 'The source changed during the build',
    'La ISO cambió durante el análisis': 'The ISO changed during inspection',
    'tamaño fuera del perfil': 'size outside the supported profile',
    'Miembro comprimido de otra revisión': 'The compressed member is from a different revision',
    'se necesita Professional SP3 x86.': 'Professional SP3 x86 is required.',
    'faltan rutas de instalación del perfil': 'required installation paths are missing',
    'Las dos copias de NTDLL.DLL difieren': 'The two copies of NTDLL.DLL differ',
    'falta el kernel esperado': 'expected kernel missing',
    'el kernel difiere del archivo suelto': 'kernel differs from the standalone file',
    'Formato de CAB inesperado': 'Unexpected CAB format',
    'Directorio CAB fuera de rango': 'CAB directory out of bounds',
    'Entrada CAB truncada': 'Truncated CAB entry',
    'Nombre CAB inesperado': 'Unexpected CAB member name',
    'CAB truncado o concatenado': 'Truncated or concatenated CAB',
    'Nombre CAB duplicado o reservado': 'Duplicate or reserved CAB member name',
    'Miembro CAB fuera de rango': 'CAB member out of bounds',
    'Tamaño expandido o inventario CAB fuera de rango': 'Expanded CAB size or member count out of bounds',
    'El inventario expandido difiere de SP3.CAB': 'Expanded member list differs from SP3.CAB',
    'Se requiere una sección de recursos de solo lectura': 'A read-only resource section is required',
    'Directorio de recursos incompleto': 'Incomplete resource directory',
    'Tabla de recursos fuera de rango': 'Resource table out of bounds',
    'Jerarquía de recursos inesperada': 'Unexpected resource hierarchy',
    'Recurso multilingüe o duplicado sin perfil': 'Unsupported multilingual or duplicate resource',
    'Entrada de idioma inesperada': 'Unexpected language entry',
    'Datos de idioma fuera del directorio': 'Language data outside the directory',
    'Sin recursos de idioma comprobables': 'No verifiable language resources',
    'Firma embebida sin perfil': 'Unsupported embedded signature',
    'el código, los enlaces o la distribución de recursos requieren otro perfil.': 'code, bindings, or resource layout require a different profile.',
    'Los recursos del kernel no se corresponden': 'The kernel resources do not match',
    'Tamaño de recurso de kernel incompatible': 'Incompatible kernel resource size',
    'La ISO original está incompleta.': 'The original ISO is incomplete.',
    'No se encontró un volumen ISO9660 válido.': 'No valid ISO9660 volume found.',
    'La ISO contiene nombres de archivo ambiguos.': 'The ISO contains ambiguous file names.',
    'Inventario de ISO fuera del límite.': 'The ISO contains too many files.',
    'El identificador de la edición excede el límite.': 'Edition identifier exceeds the size limit.',
    'Selecciona una edición x86 de Windows XP.': 'Select an x86 edition of Windows XP.',
    'No se identificó un original de Windows XP x86.': 'An original Windows XP x86 disc was not detected.',
    'La ISO no identifica una única edición Home o Professional.': 'The ISO does not identify a single Home or Professional edition.',
    'Los identificadores de edición de la ISO no coinciden.': 'The ISO edition markers do not match.',
    'Falta el identificador de instalación TXTSETUP.SIF.': 'The TXTSETUP.SIF installation marker is missing.',
    'TXTSETUP.SIF no coincide con la edición del original.': 'TXTSETUP.SIF does not match the source edition.',
    'El identificador SP3 no coincide con TXTSETUP.SIF.': 'The SP3 marker does not match TXTSETUP.SIF.',
    'PRODSPEC.INI no coincide con la edición del original.': 'PRODSPEC.INI does not match the source edition.',
    'Este catálogo corresponde a Home y Professional estándar.': 'This catalog covers standard Home and Professional editions.',
    'La ISO cambió durante su identificación.': 'The ISO changed during identification.',
    'Registro ISO truncado': 'Truncated ISO record',
    'falta una entrada libre y ordenada para el kernel': 'no suitable free directory entry for the kernel',
    'Se requiere un único árbol ISO9660 sin vistas auxiliares': 'A single ISO9660 directory tree without auxiliary views is required',
    'Tamaño o descriptor de volumen sin perfil': 'Unsupported volume size or descriptor',
    'Falta el catálogo de arranque El Torito': 'The El Torito boot catalog is missing',
    'Tamaño de SETUPLDR inesperado': 'Unexpected SETUPLDR size',
    'Espacio de código inesperado': 'Unexpected code layout',
    'SETUPLDR.BIN generado difiere de la referencia': 'Generated SETUPLDR.BIN differs from the reference',
    'Cambió el inventario del CD': 'The disc file list changed',
    'Faltan archivos del parche': 'Patch files are missing',
    'Se necesita el recibo .iso.build.json que acompaña a esta variante': 'This variant requires its accompanying .iso.build.json receipt',
    'La ISO difiere del recibo de construcción': 'The ISO does not match its build receipt',
}

# Suffixes are data supplied by the builder, such as a filename or a checksum.
PREFIXES = {
    'ISO verificada: ': 'ISO verified: ',
    'ruta de instalación diferente en ': 'different installation path in ',
    'Lista de miembros inesperada en ': 'Unexpected member list in ',
    'Membresía u orden incorrecto en ': 'Unexpected members or ordering in ',
    'Difiere la comprobación de miembros en ': 'Member verification failed in ',
    'Ubicación de Setup ausente en ': 'Missing Setup location in ',
    'Lectura de salida incorrecta: ': 'Output verification failed: ',
    'Se movió un archivo ajeno al parche: ': 'An unrelated file moved: ',
    'Cambió un archivo ajeno al parche: ': 'An unrelated file changed: ',
    'Falta ': 'Missing ',
}


def diagnostic(message, language):
    if language == 'Español':
        return message
    line = message.rstrip('\r\n')
    ending = message[len(line):]
    if line in ENGLISH_MESSAGES:
        return ENGLISH_MESSAGES[line] + ending
    for prefix, translated in PREFIXES.items():
        if line.startswith(prefix):
            return translated + line[len(prefix):] + ending
    # Input checks can prefix a nested diagnostic with a disc path or filename.
    label, sep, detail = line.partition(': ')
    if sep and detail and (label.startswith(('I386/', 'Windows XP ')) or label.upper() == label):
        return label + sep + diagnostic(detail, language) + ending
    return message
