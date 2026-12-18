"""Validate the permitted public source and ISA recipe without running laboratory code."""
import ast,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 count=0
 for p in ROOT.rglob('*.py'):
  if '.git'in p.parts:continue
  ast.parse(p.read_bytes(),filename=str(p.relative_to(ROOT)));count+=1
 recipe=json.loads((ROOT/'patches/isa-ide/values.json').read_text(encoding='utf8'));values=recipe['values']
 assert len(values)==5
 expected={('Control/CriticalDeviceDatabase/*pnp0a00','Service'):('REG_SZ','isapnp'),('Control/CriticalDeviceDatabase/*pnp0a00','ClassGUID'):('REG_SZ','{4D36E97D-E325-11CE-BFC1-08002BE10318}'),('Services/isapnp','Start'):('REG_DWORD',0),('Services/atapi','Start'):('REG_DWORD',0),('Services/atapi/Parameters','LegacyDetection'):('REG_DWORD',1)}
 assert {(v['key'],v['name']):(v['type'],v['value'])for v in values}==expected
 print('PASS:',count,'Python sources; 5 ISA values; no laboratory experiments executed')
if __name__=='__main__':main()

