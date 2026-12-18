"""Independent output identity and basic PE checks; never imports the constructor."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def pe_check(data):
    if data[:2] != b"MZ":
        return {"pe32": False}
    pe = struct.unpack_from("<I", data, 0x3c)[0]
    if data[pe:pe+4] != b"PE\0\0":
        return {"pe32": False}  # NTLDR includes a different embedded loader.
    machine, count = struct.unpack_from("<HH", data, pe+4)
    optional_size = struct.unpack_from("<H", data, pe+20)[0]
    optional = pe+24
    if machine != 0x14c or struct.unpack_from("<H",data,optional)[0] != 0x10b:
        raise ValueError("Expected x86 PE32")
    checksum_at = optional+64
    expected = struct.unpack_from("<I",data,checksum_at)[0]
    total = 0
    for at in range(0,len(data),2):
        if checksum_at <= at < checksum_at+4:
            word = 0
        else:
            word = data[at] + ((data[at+1]<<8) if at+1<len(data) else 0)
        total += word
        total = (total & 0xffff)+(total>>16)
    total = (total & 0xffff)+(total>>16)
    total = (total+len(data)) & 0xffffffff
    if total != expected:
        raise ValueError("PE checksum mismatch")
    section_at = optional+optional_size
    ranges = []
    for i in range(count):
        at = section_at+40*i
        if at+40 > len(data):
            raise ValueError("Truncated section table")
        raw_size, raw_at = struct.unpack_from("<II",data,at+16)
        if raw_size and (raw_at == 0 or raw_at+raw_size>len(data)):
            raise ValueError("Invalid PE raw section range")
        if raw_size:
            ranges.append((raw_at,raw_at+raw_size))
    ranges.sort()
    if any(a[1]>b[0] for a,b in zip(ranges,ranges[1:])):
        raise ValueError("Overlapping PE file sections")
    return {"pe32":True,"sections":count,"checksum":expected}

def verify(directory, root=ROOT):
    catalog = json.loads((root/"patches/rc5/catalog.json").read_text(encoding="utf-8"))
    report = []
    for row in catalog["files"]:
        file = directory/row["name"]
        if file.stat().st_size != row["output"]["bytes"] or sha(file) != row["output"]["sha256"]:
            raise ValueError("Output identity mismatch: "+row["name"])
        details = pe_check(file.read_bytes())
        report.append(dict(name=row["name"],identity=True,**details))
    if (directory/"NTOSKRNL.EXE").read_bytes() != (directory/"NTKRNLMP.EXE").read_bytes():
        raise ValueError("Historic RC5 UP kernel aliases differ")
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    args = parser.parse_args()
    report = verify(args.directory)
    print(json.dumps(dict(files=len(report),pe32=sum(x["pe32"] for x in report),status="EXACT_COMPONENT_SET",runtime_certified=False),indent=2))

if __name__ == "__main__":
    main()

