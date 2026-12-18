# Entradas exactas de RC5

Son archivos expandidos, no sus contenedores comprimidos. Tres archivos se generan sin entrada. Los hashes no identifican automáticamente una distribución oficial sin modificaciones.

| Archivo | Bytes entrada | SHA-256 entrada | Estado |
|---|---:|---|---|
| NTDLL.DLL | 706560 | `85a2b403e1c8524681a538bb51b38f1fd55c6a1af110d41f2bf85673ae525a07` | modified |
| HAL.DLL | 105344 | `77263ad2c7b56ca964f6055a21a303bf7f031794a8ab27d251d9d2888fe5cfba` | unchanged |
| WIN32K.SYS | 1845632 | `09ce59531786345eaa7b3a18aba53c5c6a6278c7134525ba304082bad0dd25e0` | modified |
| ADVAPI32.DLL | 617472 | `700325258ca7a2bc2d7aa6e3176194d21229bea76ea37beae117bbf87ce4ecd4` | modified |
| CRYPT32.DLL | 599040 | `6a4478f0344243427206ac99047675083e05673acfe9b037b5fa471bcf4694d8` | modified |
| WINTRUST.DLL | 176640 | `0d47359062dd32a7cca3ea6e9716491e149698827d5e65a80579dd88ed0ffba4` | modified |
| SAMLIB.DLL | 64000 | `1947b2b19f2d0c690ec880b5a92f88903d78c6bb6ee47261b3d744b5a863d562` | modified |
| KSECDD.SYS | 92288 | `fe90589415bdb3ba482d3ebe1a87a7bf1429791e8f18bcb66bf8874631cc8b2c` | modified |
| RSAENH.DLL | 208384 | `eeb1fa90db44c821b371d5f7c323b4f88e843107bba16da2acb124d6a848b257` | unchanged |
| FIPS.SYS | 44544 | `4c94ef009d778be0bdf8f812f026b96f91f641be30aa2531427a5e63dbd280da` | unchanged |
| INPORT.SYS | 13056 | `a394a7562cc7f958a5508ad7bb1713d7a90c29770eca9d673a9696a02f220ee8` | unchanged |
| SERMOUSE.SYS | 17664 | `11c35df2daebe949873b3b5534b9ab0cf293127870af483ece40dd8d719fc536` | unchanged |
| KERNEL32.DLL | 989696 | `f4ce4ae026c4da40619ec7a846eb65747d84c5ed88a77c425f545fffd53f1973` | unchanged |
| NTLDR | 250048 | `644335c778eed2c2acb701657fb337cef93bde486650878d3c6ebc2ac4d4a447` | unchanged |
| NTDETECT.COM | 47564 | `8f7186a71684dd114e89cc908ed9400192bc3a47fb288cce4c5c27d0f5d3afa4` | unchanged |
| NTOSKRNL.EXE | 2188928 | `2859cd42a8bee36e1b33f20f8d28e17ba2a96b342dea7d3a919a3ac6ac82ed2a` | modified |
| NTKRNLMP.EXE | 2188928 | `2859cd42a8bee36e1b33f20f8d28e17ba2a96b342dea7d3a919a3ac6ac82ed2a` | modified |
| DMIO.SYS | 153344 | `a73cb323b7a6410c3d3f258bf204e716adf8c84c9e4f6562c57ab73daed8ccde` | modified |
| FASTFAT.SYS | 143744 | `e6909db836af679b4f4d62c7396d6c82769cc7abb8c919c2aabfe934fce268f6` | modified |
| NDIS.SYS | 182656 | `fe0dcb728471465b39a42a7511f4133021fba5df88f88bcb5fe2ff34cfd713f9` | modified |
| PSCHED.SYS | 69120 | `35473a1be25ac289474090eb0806ac6b3035dc33d1f3df97a14bf1e361ac6ac3` | modified |
| RASL2TP.SYS | 51328 | `eae0a412a2b0f68919c32a96b3a08cc1a06585e4998819f5c9051745f63ff5ad` | modified |
| SCSIPORT.SYS | 96384 | `6c19806c00ce1178044845c1dd02562ff2fa0552aaa284115d7f151676ba52fc` | modified |
| TXTSETUP.SIF | 480367 | `5f754ea59f3735cf9524e076869c2414bf39d66387a33f371ca00775f77f63d8` | modified |
| HIVESYS.INF | 936679 | `37c6716739922bbbb58e5374ab6e65e94de335823bda49fa404193542de0c437` | modified |
| HIVEDEF.INF | 154439 | `00efcf4da1f58f7798b2a48001b1699ade27753698725056f8e0dbb7135e5189` | modified |
| HIVESFT.INF | 396943 | `78b8ec33d08eebfccac5ca93491340aa90403c1c83c8ea38ebdc5ad884729bd7` | unchanged |
| DOSNET.INF | 173587 | `bebdb5bdaecf849f1790efc36def72d9cc60e87168638d15c619483311d2c038` | modified |
| LAYOUT.INF | 417419 | `2ca08490c00cd206b2dcb32a1c24c5294ec294932a23b6cec1d993ca4121398c` | unchanged |
| SETUPLDR.BIN | 260288 | `73d8cbeb79099dcb413079b9947fad97435401148a6c037878a5dbfa61a47992` | modified |
| WINNT.SIF | 0 | — | generated |
| CMDLINES.TXT | 0 | — | generated |
| XP386.INF | 0 | — | generated |

El kernel de entrada es el mismo archivo UP para ambos nombres históricos. NTDLL y KSECDD parten de las entradas anteriores a los cambios XP486 incorporados en RC5; no se debe proporcionar su salida parcheada. HAL, cargadores y otros componentes preservados siguen siendo prerrequisitos Windows propios de la edición estudiada.

Los hashes de salida están en [catalog.json](../patches/rc5/catalog.json). No se requieren las imágenes intermedias RC1–RC4.
