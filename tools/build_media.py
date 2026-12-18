"""Build an RC5 setup overlay and optionally a new ISO from exact private inputs."""
import argparse
import hashlib
import io
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from verify_rc5 import verify

ROOT=Path(__file__).resolve().parents[1]

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def extract(cd,path):
    out=io.BytesIO();cd.get_file_from_iso_fp(out,iso_path=path);return out.getvalue()

def inventory(cd):
    records={}
    for parent,dirs,files in cd.walk(iso_path="/"):
        for name in files:
            path=parent.rstrip("/")+"/"+name
            record=cd.get_record(iso_path=path)
            records[path]=(record.extent_location(),record.data_length)
    return records

def run(args,cwd):
    p=subprocess.run([str(x)for x in args],cwd=cwd,capture_output=True,timeout=1800)
    if p.returncode:raise RuntimeError("CAB tool failed: "+(p.stdout+p.stderr).decode(errors="replace")[-2000:])

def ddf_pack(makecab,members,output,cwd):
    # A fixed member order and explicit names; CAB timestamps remain tool dependent.
    if any('"'in str(p)or '"'in n or "\n"in n for n,p in members):
        raise ValueError("Unsupported CAB path")
    lines=['.OPTION EXPLICIT','.Set Cabinet=on','.Set Compress=on',
           '.Set CompressionType=LZX','.Set CompressionMemory=21',
           '.Set MaxDiskSize=0','.Set MaxCabinetSize=0',
           '.Set CabinetNameTemplate='+output.name,
           '.Set DiskDirectory1="'+str(output.parent)+'"']
    lines+=['"'+str(p)+'" "'+name+'"'for name,p in members]
    recipe=cwd/"members.ddf";recipe.write_text("\n".join(lines)+"\n",encoding="ascii")
    run([makecab,"/F",recipe],cwd)

def build(args):
    import pycdlib
    verify(args.components)
    layout=json.loads((ROOT/"patches/rc5/media-layout.json").read_text(encoding="utf-8"))
    source_hash=sha(args.base_iso)
    if source_hash not in layout["accepted_base_iso_sha256"]:
        raise ValueError("Unrecognized base ISO; no name-only matching")
    if args.output.exists()or(args.iso and args.iso.exists()):
        raise ValueError("Output already exists")
    # Bound workspace before opening cabinets. Never allocates a VM image.
    required=512*1024*1024+(args.base_iso.stat().st_size+64*1024*1024 if args.iso else 0)
    free=shutil.disk_usage(args.output.parent).free
    if free < required+10*1024**3:raise ValueError("Insufficient storage including 10 GiB reserve")
    cd=pycdlib.PyCdlib();cd.open(str(args.base_iso))
    records=inventory(cd)
    for n,paths in layout["placements"].items():
        for path in paths:
            if "!"not in path and path not in records and n not in ("NTOSKRNL.EXE","NTKRNLMP.EXE","WINNT.SIF","CMDLINES.TXT","XP386.INF"):
                raise ValueError("Missing expected setup path: "+path)
    if args.plan:
        cd.close()
        print(json.dumps(dict(mode="plan",base_sha256=source_hash,components=33,workspace_budget_bytes=required,free_bytes=free),indent=2))
        return
    makecab=shutil.which("makecab.exe");expand=shutil.which("expand.exe")
    if not makecab or not expand:raise ValueError("Windows makecab.exe and expand.exe required")
    args.output.mkdir()
    replacements={};cab_reports=[]
    # Temporary files only inside this newly created output directory.
    temp_parent=args.output.resolve()
    with tempfile.TemporaryDirectory(prefix=".cab-work-",dir=temp_parent) as td:
        work=Path(td)
        for index,(name,paths)in enumerate(layout["placements"].items()):
            for number,path in enumerate(paths):
                if "!"in path:continue
                target=args.output/path.lstrip("/");target.parent.mkdir(parents=True,exist_ok=True)
                component=args.components/name
                if path.endswith((".DL_",".SY_",".EX_")):
                    folder=work/(str(index)+"-"+str(number));folder.mkdir()
                    old=folder/path.rsplit("/",1)[-1];old.write_bytes(extract(cd,path))
                    old_members=folder/"old";old_members.mkdir();run([expand,"-r",old,old_members],folder)
                    files=list(old_members.iterdir())
                    if len(files)!=1 or not files[0].is_file():raise ValueError("Expected single CAB member")
                    ddf_pack(makecab,[(files[0].name,component)],target,folder)
                    check=folder/"check";check.mkdir();run([expand,"-r",target,check],folder)
                    actual=list(check.iterdir())
                    if len(actual)!=1 or actual[0].name.casefold()!=files[0].name.casefold() or sha(actual[0])!=sha(component):
                        raise ValueError("Compressed direct-copy verification failed: "+path+" expected "+files[0].name+" actual "+str([(f.name,sha(f))for f in actual]))
                else:
                    target.write_bytes(component.read_bytes())
                replacements[path]=target
        # RC5 updates matching members of SP3.CAB. DRIVER.CAB stays unchanged.
        cabinet="/I386/SP3.CAB";folder=work/"sp3";folder.mkdir()
        old=folder/"source.cab";old.write_bytes(extract(cd,cabinet))
        members=folder/"old";members.mkdir();run([expand,"-F:*",old,members],folder)
        source_files=sorted(members.iterdir(),key=lambda x:x.name.casefold())
        if len(source_files)!=368 or not all(f.is_file()for f in source_files):
            raise ValueError("Unexpected SP3 cabinet inventory")
        lookup={f.name.casefold():f for f in args.components.iterdir()if f.is_file()}
        packed=[];expected={}
        for f in source_files:
            source=lookup.get(f.name.casefold(),f)
            packed.append((f.name,source));expected[f.name]=sha(source)
        target=args.output/"I386/SP3.CAB";ddf_pack(makecab,packed,target,folder)
        checked=folder/"checked";checked.mkdir();run([expand,"-F:*",target,checked],folder)
        if {f.name:sha(f)for f in checked.iterdir()}!=expected:raise ValueError("SP3 members changed or missing")
        replacements[cabinet]=target
        cab_reports.append(dict(path=cabinet,members=len(expected),member_sha256=expected))
        # Check protected mouse files without expanding all 4,406 driver members.
        original=work/"driver.cab";original.write_bytes(extract(cd,"/I386/DRIVER.CAB"))
        mouse=work/"mouse";mouse.mkdir()
        for name in layout["unchanged_in_driver_cab"]:
            run([expand,"-F:"+name,original,mouse],work)
            matches=[f for f in mouse.iterdir()if f.name.casefold()==name.casefold()]
            if len(matches)!=1 or sha(matches[0])!=sha(args.components/name):
                raise ValueError("Protected mouse reference differs")
    receipt=dict(format="xp386-media-overlay-1",base_iso_sha256=source_hash,
                 files={p:dict(bytes=f.stat().st_size,sha256=sha(f))for p,f in replacements.items()},
                 remove=layout["remove"],cabinet_checks=cab_reports,
                 runtime_certified=False,iso_reference_identity_claimed=False)
    (args.output/"MEDIA-VERIFIED.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    if args.iso:
        write_iso(cd,args.base_iso,args.iso,records,replacements,layout["remove"])
        receipt["new_iso"]=dict(sha256=sha(args.iso),bytes=args.iso.stat().st_size)
        (args.output/"MEDIA-VERIFIED.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    cd.close()
    print(json.dumps(dict(mode="overlay",files=len(replacements),iso_written=bool(args.iso),runtime_certified=False),indent=2))

def write_iso(cd,source,destination,records,replacements,remove):
    # Preserve existing extent aliases and independently compare unchanged bytes.
    catalog_extent=cd.eltorito_boot_catalog.extent_location()
    boot_count=cd.eltorito_boot_catalog.initial_entry.sector_count*512
    with source.open("rb")as f:
        f.seek(cd.eltorito_boot_catalog.initial_entry.load_rba*2048);boot=f.read(boot_count)
    groups={};added={}
    for path,file in replacements.items():
        if path not in records:
            added[path]=file;continue
        extent=records[path]
        if extent in groups and sha(groups[extent][1])!=sha(file):raise ValueError("Conflicting extent aliases")
        groups[extent]=(path,file)
    all_changed={}
    for extent,(main,file)in groups.items():
        aliases=[p for p,e in records.items()if e==extent and p not in remove]
        cd.rm_file(iso_path=main);cd.add_file(str(file),iso_path=main)
        for alias in aliases:
            all_changed[alias]=file
            if alias!=main:cd.add_hard_link(iso_old_path=main,iso_new_path=alias)
    for path in remove:
        if path in records:cd.rm_file(iso_path=path)
    cd.interchange_level=4
    if any(p.startswith("/$OEM$/")for p in added):
        try:cd.get_record(iso_path="/$OEM$")
        except Exception:cd.add_directory(iso_path="/$OEM$")
    for path,file in added.items():cd.add_file(str(file),iso_path=path);all_changed[path]=file
    cd.write(str(destination))
    import pycdlib
    check=pycdlib.PyCdlib();check.open(str(destination));now=inventory(check)
    if set(now)!=(set(records)-set(remove))|set(added):raise ValueError("ISO path set differs")
    for path,file in all_changed.items():
        if hashlib.sha256(extract(check,path)).hexdigest()!=sha(file):raise ValueError("ISO replacement differs")
    with source.open("rb")as old,destination.open("rb")as new:
        for path,(offset,size)in records.items():
            if path in all_changed or path in remove or offset==catalog_extent:continue
            other,other_size=now[path]
            if size!=other_size:raise ValueError("Unchanged ISO file size differs")
            old.seek(offset*2048);new.seek(other*2048)
            remaining=size
            while remaining:
                n=min(1024*1024,remaining)
                if old.read(n)!=new.read(n):raise ValueError("Unchanged ISO content differs: "+path)
                remaining-=n
        new.seek(check.eltorito_boot_catalog.initial_entry.load_rba*2048)
        if new.read(boot_count)!=boot:raise ValueError("El Torito boot image differs")
    for extent,(main,file)in groups.items():
        paths=[p for p,e in records.items()if e==extent and p not in remove]
        if len({now[p]for p in paths})>1:raise ValueError("Extent aliases not preserved")
    check.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base-iso",type=Path,required=True)
    p.add_argument("--components",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--iso",type=Path,help="Optional NEW image; historical byte identity not promised")
    p.add_argument("--plan",action="store_true")
    args=p.parse_args()
    args.base_iso=args.base_iso.resolve();args.components=args.components.resolve();args.output=args.output.resolve()
    if args.iso:args.iso=args.iso.resolve()
    build(args)
if __name__=="__main__":main()

