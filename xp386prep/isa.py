"""Five documented ISA/IDE setup values; byte-preserving offline INF update."""
import csv,hashlib,io,re

VALUES=(
 ("Control\\CriticalDeviceDatabase\\*pnp0a00","Service",0,"isapnp"),
 ("Control\\CriticalDeviceDatabase\\*pnp0a00","ClassGUID",0,"{4D36E97D-E325-11CE-BFC1-08002BE10318}"),
 ("Services\\isapnp","Start",0x10001,"0"),
 ("Services\\atapi","Start",0x10001,"0"),
 ("Services\\atapi\\Parameters","LegacyDetection",0x10001,"1"))
PREFIX="SYSTEM\\CurrentControlSet\\"

def encoding(data):
    if data.startswith(b"\xff\xfe"):return b"\xff\xfe","utf-16le"
    if data.startswith(b"\xfe\xff"):return b"\xfe\xff","utf-16be"
    return b"","latin1"

def render(newline="\r\n"):
    lines=[]
    for key,name,kind,value in VALUES:
        literal='"'+value+'"'if kind==0 else value
        lines.append('HKLM,"'+PREFIX+key+'","'+name+'",'+hex(kind)+','+literal)
    return newline.join(lines)+newline

def section(data):
    bom,codec=encoding(data);text=data[len(bom):].decode(codec)
    # Split on LF explicitly to preserve legacy NEL bytes and original line endings.
    lines=text.split("\n")
    at=0;active=None;start=None;ranges=[]
    for index,line in enumerate(lines):
        match=re.match(r"^\s*\[([^\]]+)\]\s*(?:;.*)?$",line.rstrip("\r"),re.ASCII)
        if match:
            if active=="addreg":ranges.append((start,at))
            active=match.group(1).casefold()
            if active=="addreg":
                start=at+len(line)+(1 if index<len(lines)-1 else 0)
        at+=len(line)+(1 if index<len(lines)-1 else 0)
    if active=='addreg':ranges.append((start,len(text)))
    if not ranges:raise ValueError("Missing [AddReg] section")
    return bom,codec,text,ranges

def effective_values(data):
    _,_,text,ranges=section(data)
    wanted={(PREFIX+k).casefold()+"/"+n.casefold()for k,n,_,_ in VALUES}
    result={}
    for line in '\n'.join(text[start:end]for start,end in ranges).split("\n"):
        clean=line.strip()
        if not clean or clean.startswith(";"):continue
        quoted=False;index=0
        while index<len(clean):
            char=clean[index]
            if char=='"':
                if quoted and index+1<len(clean)and clean[index+1]=='"':index+=2;continue
                quoted=not quoted
            if char==';'and not quoted:
                clean=clean[:index];break
            index+=1
        fields=next(csv.reader(io.StringIO(clean),skipinitialspace=True))
        if len(fields)<4 or fields[0].casefold()!="hklm":continue
        key=fields[1].casefold()+"/"+fields[2].casefold()
        if key not in wanted:continue
        flag=int(fields[3]or "0",0)
        if flag&4:result.pop(key,None);continue
        if flag&16:continue
        if flag&2 and key in result:continue
        if flag&32 and key not in result:continue
        if len(fields)<5:raise ValueError("Missing target registry value")
        result[key]=(flag&0xffff0001,fields[4].strip())
    return result

def verify(data):
    actual=effective_values(data)
    for key,name,kind,value in VALUES:
        found=actual.get((PREFIX+key).casefold()+"/"+name.casefold())
        if found is None or found[0]!=kind:raise ValueError("Missing/wrong ISA type: "+name)
        got=found[1].casefold()if kind==0 else str(int(found[1],0))
        if got!=value.casefold():raise ValueError("Wrong ISA value: "+name)
    return 5

def update(data,expected_sha256):
    if hashlib.sha256(data).hexdigest()!=expected_sha256:
        raise ValueError("Wrong source INF hash")
    try:
        verify(data)
        return data,dict(changed=False,values=5)
    except ValueError:
        pass
    bom,codec,text,ranges=section(data)
    start,end=ranges[-1]
    newline="\r\n"if "\r\n"in text else "\n"
    before=text[:end];after=text[end:]
    separator=""if not before or before.endswith("\n")else newline
    block=separator+"; XP386 documented ISA/IDE override"+newline+render(newline)
    result=bom+(before+block+after).encode(codec)
    if result[:len(bom)+len(before.encode(codec))]!=data[:len(bom)+len(before.encode(codec))]:
        raise ValueError("Original INF prefix changed")
    if not result.endswith(after.encode(codec)):raise ValueError("Original INF suffix changed")
    verify(result)
    return result,dict(changed=True,values=5,scope="Offline hive template; no runtime binding certificate")

