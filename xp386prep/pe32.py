"""Read-only PE32 inspection from original standalone project sources.

This module contains no Windows offsets, patch activation or section writer.
"""
import hashlib,struct

def align(value,boundary):
    if boundary<=0 or boundary&(boundary-1):raise ValueError("Alignment must be a power of two")
    return (value+boundary-1)&~(boundary-1)

def span(data,offset,size):
    if offset<0 or size<0 or offset+size>len(data):raise ValueError("PE range outside file")
    return data[offset:offset+size]

def checksum(data,field):
    span(data,field,4)
    if field&1:raise ValueError("Unaligned checksum field")
    total=0
    for at in range(0,len(data),2):
        word=0 if field<=at<field+4 else data[at]+((data[at+1]<<8)if at+1<len(data)else 0)
        total+=word;total=(total&0xffff)+(total>>16)
    total=(total&0xffff)+(total>>16)
    return (total+len(data))&0xffffffff

class PE32:
    def __init__(self,data):
        self.data=bytes(data)
        if span(data,0,2)!=b"MZ":raise ValueError("Missing MZ")
        self.pe=struct.unpack("<I",span(data,0x3c,4))[0]
        if self.pe<64 or self.pe&3 or span(data,self.pe,4)!=b"PE\0\0":
            raise ValueError("Invalid PE header")
        machine,self.count=struct.unpack("<HH",span(data,self.pe+4,4))
        if machine!=0x14c or not 1<=self.count<=96:raise ValueError("Expected bounded x86 section table")
        self.optional=self.pe+24
        self.optional_size=struct.unpack("<H",span(data,self.pe+20,2))[0]
        if self.optional_size<96 or struct.unpack("<H",span(data,self.optional,2))[0]!=0x10b:
            raise ValueError("Expected PE32 optional header")
        span(data,self.optional,self.optional_size)
        get=lambda at:struct.unpack("<I",span(data,self.optional+at,4))[0]
        self.entry=get(16);self.image_base=get(28)
        self.section_alignment=get(32);self.file_alignment=get(36)
        align(0,self.section_alignment);align(0,self.file_alignment)
        if self.file_alignment<512 and self.file_alignment!=self.section_alignment:
            raise ValueError("Invalid low-alignment image")
        if self.file_alignment>65536 or self.section_alignment<self.file_alignment:
            raise ValueError("Unsupported PE alignment")
        self.image_size=get(56);self.header_size=get(60);self.checksum_at=self.optional+64
        if self.header_size>len(data):raise ValueError("Truncated headers")
        count=get(92)
        if count>16 or 96+8*count>self.optional_size:raise ValueError("Invalid directory count")
        self.directories=[struct.unpack("<II",span(data,self.optional+96+i*8,8))for i in range(count)]
        self.directories.extend([(0,0)]*(16-count))
        self.table=self.optional+self.optional_size
        if self.table+self.count*40>self.header_size:raise ValueError("Section table outside headers")
        self.sections=[]
        for i in range(self.count):
            at=self.table+i*40
            name,vsize,va,rsize,raw=struct.unpack("<8sIIII",span(data,at,24))
            flags=struct.unpack("<I",span(data,at+36,4))[0]
            if raw and rsize:
                span(data,raw,rsize)
                if raw<self.header_size:raise ValueError("Raw section overlaps headers")
            if rsize and not raw:raise ValueError("Missing section raw pointer")
            if va<self.header_size or va%self.section_alignment:raise ValueError("Invalid section RVA")
            if raw%self.file_alignment or rsize%self.file_alignment:raise ValueError("Invalid file alignment")
            self.sections.append(dict(name=name.rstrip(b"\0").decode("ascii",errors="replace"),
                                      va=va,virtual_size=vsize,raw=raw,raw_size=rsize,flags=flags,header=at))
        for which,size in (("raw","raw_size"),("va","virtual_size")):
            intervals=sorted((s[which],s[which]+(max(s[size],s["raw_size"])if which=="va"else s[size]))
                             for s in self.sections if s[size]or(which=="va"and s["raw_size"]))
            if any(a[1]>b[0]for a,b in zip(intervals,intervals[1:])):
                raise ValueError("Overlapping PE section ranges")
        end=max(s["va"]+max(s["virtual_size"],s["raw_size"])for s in self.sections)
        if self.image_size<align(end,self.section_alignment):raise ValueError("Image size truncates sections")

    def offset(self,rva,size=1):
        if rva<0 or size<=0:raise ValueError("Invalid RVA request")
        if rva+size<=self.header_size:return rva
        candidates=[s for s in self.sections if s["va"]<=rva and rva+size<=s["va"]+s["raw_size"]]
        if len(candidates)!=1:raise ValueError("RVA not entirely backed by one raw section")
        s=candidates[0];return s["raw"]+rva-s["va"]

    def string(self,rva,limit=512):
        at=self.offset(rva)
        for n in range(limit):
            if self.offset(rva+n)!=at+n:raise ValueError("String crosses a raw range")
            if self.data[at+n]==0:
                return self.data[at:at+n].decode("ascii")
        raise ValueError("Unterminated bounded string")

    def virtual_section(self,rva,size=1):
        if rva<0 or size<=0:raise ValueError('Invalid virtual span')
        owners=[s for s in self.sections if s['va']<=rva and rva+size<=s['va']+max(s['virtual_size'],s['raw_size'])]
        if len(owners)!=1:raise ValueError('RVA has no unique mapped section')
        return owners[0]

    def exports(self):
        rva,size=self.directories[0]
        if not rva and not size:return {}
        if not rva or size<40:raise ValueError("Invalid export directory")
        off=self.offset(rva,40)
        _,_,_,_,_,base,functions,names,ft,nt,ot=struct.unpack("<IIHHIIIIIII",span(self.data,off,40))
        if functions>65536 or names>65536 or names>functions:raise ValueError("Export table too large")
        funcs=struct.unpack("<"+"I"*functions,span(self.data,self.offset(ft,functions*4),functions*4))if functions else ()
        name_rvas=struct.unpack("<"+"I"*names,span(self.data,self.offset(nt,names*4),names*4))if names else ()
        ords=struct.unpack("<"+"H"*names,span(self.data,self.offset(ot,names*2),names*2))if names else ()
        result={}
        for nr,ordinal in zip(name_rvas,ords):
            if ordinal>=len(funcs):raise ValueError("Export ordinal outside table")
            name=self.string(nr)
            if name in result:raise ValueError("Duplicate export")
            target=funcs[ordinal]
            forwarded=rva<=target<rva+size
            section=self.virtual_section(target)if target and not forwarded else None
            backed=bool(section and target-section['va']<section['raw_size'])
            result[name]=dict(rva=target,ordinal=base+ordinal,forwarded=forwarded,
                              file_backed=backed,executable=bool(section and section['flags']&0x20000000),
                              forwarder=self.string(target)if forwarded else None)
        return result

    def relocations(self):
        rva,size=self.directories[5]
        if not rva and not size:return []
        if not rva or size<8:raise ValueError("Invalid relocation directory")
        data=span(self.data,self.offset(rva,size),size);at=0;out=[]
        while at<size:
            page,n=struct.unpack("<II",span(data,at,8))
            if n<8 or n%4 or at+n>size:raise ValueError("Invalid relocation block")
            for index in range((n-8)//2):
                value=struct.unpack("<H",span(data,at+8+index*2,2))[0];kind=value>>12
                if kind not in (0,3):raise ValueError("Unsupported relocation kind")
                if kind:
                    target=page+(value&4095);self.offset(target,4);out.append(target)
            at+=n
        if len(set(out))!=len(out):raise ValueError("Duplicate relocation")
        return out

    def report(self):
        return dict(machine="i386",bytes=len(self.data),sha256=hashlib.sha256(self.data).hexdigest(),
                    entry_rva=self.entry,image_base=self.image_base,image_size=self.image_size,
                    checksum_valid=checksum(self.data,self.checksum_at)==struct.unpack_from("<I",self.data,self.checksum_at)[0],
                    sections=self.sections,exports=self.exports(),relocations=self.relocations(),
                    embedded_certificate_present=any(self.directories[4]),
                    windows_profile_bound=False)

