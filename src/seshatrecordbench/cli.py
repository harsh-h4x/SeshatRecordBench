"""Local benchmark CLI: no model clients, network or credential use."""
import argparse
import json
import sys
from pathlib import Path

from .core import BenchmarkError, first_choice, load_jsonl, score, validate
from . import __version__


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub=parser.add_subparsers(dest="command", required=True)
    for name in ("validate","score","baseline"):
        p=sub.add_parser(name)
        p.add_argument("--cases",type=Path,required=True)
        if name!="baseline":
            p.add_argument("--gold",type=Path,required=True)
        if name=="score":
            p.add_argument("--predictions",type=Path,required=True)
    args=parser.parse_args()
    try:
        cases=load_jsonl(args.cases)
        if args.command=="baseline":
            for row in first_choice(cases):
                print(json.dumps(row,sort_keys=True))
            return 0
        gold=load_jsonl(args.gold)
        if args.command=="validate":
            c,g=validate(cases,gold)
            result={"validated_cases":len(c),"validated_gold":len(g),"split":next(iter(c.values()))["split"]}
        else:
            result=score(cases,gold,load_jsonl(args.predictions))
        print(json.dumps(result,sort_keys=True,indent=2))
        return 0
    except BenchmarkError as exc:
        print(json.dumps(exc.as_dict(),sort_keys=True),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
