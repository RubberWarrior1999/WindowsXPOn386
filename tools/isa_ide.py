"""Render/verify the five historical ISA values in an offline setup INF."""
import argparse
import csv
import io
import json
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def values():
    return json.loads((ROOT/"patches/isa-ide/values.json").read_text(encoding="utf-8"))["values"]

def render():
    lines = ["; Offline setup AddReg fragment; not a host registry installer.",
             "[XP386.ISA.AddReg]"]
    for item in values():
        key = "SYSTEM\\CurrentControlSet\\" + item["key"].replace("/", "\\")
        text = '"'+str(item["value"])+'"' if item["type"] == "REG_SZ" else str(item["value"])
        flag = "0x00000000" if item["type"] == "REG_SZ" else "0x00010001"
        lines.append('HKLM,"'+key+'","'+item["name"]+'",'+flag+','+text)
    return "\r\n".join(lines)+"\r\n"

def verify(raw):
    text = raw.decode("utf-16") if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else raw.decode("cp1252")
    active = ""; applied = {}; sections = {}
    for line in text.splitlines():
        clean = line.strip()
        if clean.startswith("[") and "]" in clean:
            active = clean[1:clean.index("]")].casefold()
        elif clean and not clean.startswith(";"):
            sections.setdefault(active,[]).append(clean)
    # XP HIVESYS is a hive-generation template whose operative section is AddReg.
    if "addreg" not in sections:
        raise ValueError("Missing [AddReg] hive-template section")
    wanted={(('SYSTEM\\CurrentControlSet\\'+x['key'].replace('/','\\')).casefold(),x['name'].casefold()) for x in values()}
    for line in sections["addreg"]:
        fields = next(csv.reader(io.StringIO(line),skipinitialspace=True))
        if len(fields)<5 or fields[0].casefold()!="hklm":
            continue
        key,name,flag,value=fields[1:5]
        identity=(key.casefold(),name.casefold())
        if identity not in wanted:
            continue
        flag=int(flag.strip() or '0',0)
        # FLG_ADDREG_NOCLOBBER preserves an earlier existing value.
        if flag & 2 and identity in applied:
            continue
        applied[identity]=(flag & 0xffff0001,value)
    for item in values():
        identity=(("SYSTEM\\CurrentControlSet\\"+item["key"].replace("/","\\")).casefold(),item["name"].casefold())
        actual=applied.get(identity)
        expected_flag=0 if item["type"]=="REG_SZ" else 0x10001
        if actual is None or actual[0]!=expected_flag:
            raise ValueError("Missing/wrong ISA value type: "+item["key"]+"/"+item["name"])
        expected=str(item["value"])
        if (actual[1].casefold() if expected_flag==0 else str(int(actual[1],0))) != expected.casefold():
            raise ValueError("Wrong ISA value: "+item["key"]+"/"+item["name"])
    return 5

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify",type=Path)
    args=parser.parse_args()
    if args.verify:
        print(json.dumps(dict(isa_values=verify(args.verify.read_bytes()),scope="Offline AddReg template; not runtime device binding")))
    else:
        print(render(),end="")

if __name__=="__main__":
    main()

