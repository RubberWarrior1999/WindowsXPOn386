"""Generate disabled kernel source index/recovery maps; never emits a patched NTOSKRNL."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from xp386prep.kernel_bundle import build

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--original',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    try:print(json.dumps(build(a.original.read_bytes(),a.output),indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError)as error:p.exit(2,str(error)+'\n')

if __name__=='__main__':main()
