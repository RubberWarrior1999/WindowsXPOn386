# Windows XP on 386

[Español — Windows XP para 386](README.es.md)

Windows XP on 386 is an experimental compatibility patch and ISO builder for running Windows XP Professional SP3 x86 on a single 80386-class CPU. The project covers ISA/IDE installation, processors without CPUID, and compatibility with instructions such as BSWAP and CMPXCHG8B (CX8).

## Build an ISO

You need Windows, Python 3.11 or later with Tk, an original XP Professional SP3 x86 disc image, and a privately supplied copy of the reference kernel. The builder checks the Setup components on your disc. The required NTOSKRNL.EXE is 11,374,848 bytes, with SHA-256 `0193419687b634126f965c1480252032469781d0a5d542e155c3f46e6d9b8552`. Building that kernel from the original CD alone is still an open part of the project.

From the repository root, install the ISO reader and launch the desktop app.

```powershell
python -m pip install -r requirements-source-media.txt
python WindowsXPOn386.pyw
```

The app starts in English. Choose **Español** in the **Language** menu to switch at any time. Your selected files and any running operation stay in place.

Select the original ISO, the reference kernel, and a new output filename. To build and verify from PowerShell, run:

```powershell
python tools/build_setup_iso.py --inspect "C:\media\xp-original.iso"
python tools/build_setup_iso.py --iso "C:\media\xp-original.iso" --kernel "C:\private\NTOSKRNL.EXE" --output "C:\media\windows-xp-386.iso"
python tools/build_setup_iso.py --verify "C:\media\windows-xp-386.iso"
```

Keep the generated `.iso.build.json` receipt with the ISO. The English X14-73974 reference build produces SHA-256 `9bdd009547675d2b61719e406df511b9f0e473daab9d006a3bbb551fbf465e16`. Other compatible discs receive their own output hash. See the [installation guide in Spanish](docs/INSTALL-ISO.md) for storage requirements, supported disc layouts, and language checks.

## What has been tested

Setup loaded the reference kernel and began copying files to an IDE disk on an emulated 386DX with 64 MiB of RAM. A separate, previously installed disk reached the desktop. A fresh installation from the generated CD through to the desktop still needs verification. The builder also passed a controlled localization test. Testing an original Spanish retail disc remains pending.

The [research index](docs/INDEX.md) links the [ISA/IDE findings](docs/IDE-ISA.md), [CPUID selection](docs/WITHOUT-CPUID.md), [CX8 research](docs/CX8.md), and [component generators](docs/COMPONENT-GENERATORS.md). The [Spanish readme](README.es.md) includes the historical references and additional reproduction commands.
