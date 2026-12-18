"""Deterministic file-only preparation artifacts, never Windows installation."""
import hashlib,json
from pathlib import Path
from . import VERSION
from .generators import bank
from .verify_code import verify_bank

def canonical(value):
    return (json.dumps(value,indent=2,sort_keys=True)+"\n").encode("utf-8")

def build_bank(output,family,has_fpu):
    output=Path(output)
    if output.exists():raise ValueError("Choose a new output directory")
    programs=bank(family,has_fpu)
    files={};rows=[]
    for p in programs:
        code=p.code;assembly=p.assembler.text().encode("utf-8")
        listing=canonical(p.assembler.listing)
        files[p.name+".bin"]=code;files[p.name+".asm"]=assembly;files[p.name+".listing.json"]=listing
        rows.append(dict(name=p.name,bytes=len(code),sha256=hashlib.sha256(code).hexdigest(),
                         assembly_sha256=hashlib.sha256(assembly).hexdigest(),
                         listing_sha256=hashlib.sha256(listing).hexdigest(),labels=p.assembler.labels,contract=p.contract))
    manifest=dict(format="xp386-source-bank-1",generator_version=VERSION,
                  synthetic_cpuid=dict(family=family,fpu=has_fpu),programs=rows,
                  historical_RC5_identity_claimed=False,windows_profile=None)
    files["bank.json"]=canonical(manifest)
    output.mkdir(parents=False)
    for name,data in files.items():
        with (output/name).open("xb")as f:f.write(data)
    report=verify_bank(output)
    with (output/"STATIC-VERIFIED.json").open("xb")as f:f.write(canonical(report))
    return dict(programs=len(rows),machine_code_bytes=sum(r["bytes"]for r in rows),
                windows_integrated=False,cpu_tested=False)

