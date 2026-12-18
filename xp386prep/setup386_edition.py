"""Read-only XP edition detection and SHA-bound profile selection."""
from pathlib import Path
import io,re
from .original import hash_file
import struct
def logical(path):return '/'.join(x.rsplit(';',1)[0]for x in path.lstrip('/').split('/'))
def check_volume(path):
 with Path(path).open('rb')as f:
  for n in range(16,256):
   f.seek(n*2048);b=f.read(2048)
   if len(b)!=2048 or b[1:6]!=b'CD001':break
   if b[0]==1:
    a=struct.unpack_from('<I',b,80)[0];z=struct.unpack_from('>I',b,84)[0]
    if a!=z or a*2048>Path(path).stat().st_size:raise ValueError('La ISO original está incompleta.')
    return
 raise ValueError('No se encontró un volumen ISO9660 válido.')

LABELS={'home':'Windows XP Home Edition','professional':'Windows XP Professional'}
TARGETS=('edition','service_pack','architecture')
def text_decode(data):
 if data.startswith((b'\xff\xfe',b'\xfe\xff')):return data.decode('utf-16')
 if data.startswith(b'\xef\xbb\xbf'):return data.decode('utf-8-sig')
 return data.decode('latin1')
def index_iso(cd):
 out={};directories=set()
 for parent,dirs,files in cd.walk(iso_path='/'):
  directories.add(logical(parent).casefold())
  for name in files:
   path=parent.rstrip('/')+'/'+name;key=logical(path).casefold()
   if key in out:raise ValueError('La ISO contiene nombres de archivo ambiguos.')
   out[key]=path
   if len(out)>100000:raise ValueError('Inventario de ISO fuera del límite.')
 return out,directories
def small_file(cd,index,name,limit):
 path=index.get(name.casefold())
 if not path:return None
 record=cd.get_record(iso_path=path)
 if not 0<record.data_length<=limit:raise ValueError('El identificador de la edición excede el límite.')
 data=io.BytesIO();cd.get_file_from_iso_fp(data,iso_path=path);return data.getvalue()
def assignments(text):
 # SIF repeats sections and contains percent placeholders; no interpolation.
 out={}
 for line in text.splitlines():
  match=re.match(r'^\s*([A-Za-z][A-Za-z0-9_]*)\s*=\s*(.*?)\s*(?:;.*)?$',line)
  if match:out.setdefault(match[1].casefold(),[]).append(match[2].strip().strip('"').strip())
 return out
def detect(source,fingerprint=True):
 import pycdlib
 source=Path(source).resolve();before=source.stat();check_volume(source)
 cd=pycdlib.PyCdlib();cd.open(str(source))
 try:
  index,dirs=index_iso(cd)
  if 'amd64'in dirs or 'ia64'in dirs:raise ValueError('Selecciona una edición x86 de Windows XP.')
  if 'i386'not in dirs or 'win51'not in index:raise ValueError('No se identificó un original de Windows XP x86.')
  present=[edition for edition,tag in [('home','win51ic'),('professional','win51ip')]if tag in index]
  if len(present)!=1:raise ValueError('La ISO no identifica una única edición Home o Professional.')
  edition=present[0];tag='win51ic'if edition=='home'else 'win51ip'
  other='win51ip'if edition=='home'else 'win51ic'
  if any((other+'.sp'+str(n))in index for n in [1,2,3]):raise ValueError('Los identificadores de edición de la ISO no coinciden.')
  packs=[n for n in [1,2,3]if tag+'.sp'+str(n)in index];sp=max(packs,default=0)
  product=small_file(cd,index,'i386/prodspec.ini',256*1024)
  sif=small_file(cd,index,'i386/txtsetup.sif',2*1024*1024)
  if sif is None:raise ValueError('Falta el identificador de instalación TXTSETUP.SIF.')
  config=assignments(text_decode(sif))
  tag_values=[value.lstrip('\\/').casefold()for key in ['cdtagfile','cdtagfilei']for value in config.get(key,[])]
  recognized={value for value in tag_values if value in ['win51ic','win51ip']}
  if recognized!={tag}:raise ValueError('TXTSETUP.SIF no coincide con la edición del original.')
  sp_tags=[v.lstrip('\\/').casefold()for v in config.get('spcdtagfilei',[])]
  if sp==3 and tag+'.sp3'not in sp_tags:raise ValueError('El identificador SP3 no coincide con TXTSETUP.SIF.')
  language=None;product_name=None
  if product:
   props=assignments(text_decode(product));product_name=next(iter(props.get('product',[])),None);language=next(iter(props.get('localization',[])),None)
   if product_name:
    name=product_name.casefold()
    if ('professional'in name and edition!='professional')or('home'in name and edition!='home'):raise ValueError('PRODSPEC.INI no coincide con la edición del original.')
  if any(d.startswith(('cmpnents/mediactr','cmpnents/tabletpc'))for d in dirs):raise ValueError('Este catálogo corresponde a Home y Professional estándar.')
  result=dict(edition=edition,display_name=LABELS[edition]+(' SP'+str(sp)if sp else ''),service_pack=sp,architecture='x86',
       language=language,product_name=product_name,edition_marker=tag.upper(),identification='root marker + TXTSETUP.SIF; PRODSPEC cross-check',
       source=dict(path=str(source),bytes=before.st_size))
 finally:cd.close()
 if fingerprint:result['source']['sha256']=hash_file(source)['sha256']
 after=source.stat()
 if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('La ISO cambió durante su identificación.')
 return result
