"""Offline, source-only compatibility preparation; never patches a live OS."""
import argparse
import json
from pathlib import Path
from .artifacts import build_bank
from .verify_code import verify_bank


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    g=sub.add_parser('generate')
    g.add_argument('--out',type=Path,required=True)
    g.add_argument('--family',type=int,choices=(3,4),required=True)
    g.add_argument('--fpu',choices=('present','absent'),required=True)
    v=sub.add_parser('verify-bank');v.add_argument('directory',type=Path)
    r=sub.add_parser('prepare')
    source=r.add_mutually_exclusive_group(required=True)
    source.add_argument('--iso',type=Path);source.add_argument('--inputs',type=Path)
    r.add_argument('--out',type=Path)
    r.add_argument('--plan',action='store_true')
    r.add_argument('--family',type=int,choices=(3,4),default=3)
    r.add_argument('--fpu',choices=('present','absent'),default='absent')
    args=p.parse_args()
    try:
        if args.command=='generate':result=build_bank(args.out,args.family,args.fpu=='present')
        elif args.command=='verify-bank':result=verify_bank(args.directory)
        else:
            from .preparation import main as prepare
            result=prepare(args)
        print(json.dumps(result,indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError) as error:
        p.exit(2,str(error)+'\n')


if __name__=='__main__':main()
