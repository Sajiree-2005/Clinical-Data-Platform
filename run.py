#!/usr/bin/env python3
"""python run.py --data <folder>   builds, answers the research question and serves the UI."""
import argparse, os
from clinical.demo import write_demo
from clinical.pipeline import Build
from clinical.query import QueryEngine, RESEARCH
from clinical.server import serve

parser = argparse.ArgumentParser(description=__doc__)
source = parser.add_mutually_exclusive_group(required=True)
source.add_argument("--data", help="folder holding the four CSV files")
source.add_argument("--demo", action="store_true", help="use invented demo patients")
parser.add_argument("--out", default="out")
parser.add_argument("--no-shift", action="store_true", help="keep real dates (for checking invariance only)")
parser.add_argument("--no-serve", action="store_true")
parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
args = parser.parse_args()

if args.demo:
    args.data = os.path.join(args.out, "demo-data"); write_demo(args.data)
report = Build(args.data, args.out, shift=not args.no_shift).run()
for name, f in report["files"].items():
    print(f"{name:13} read {f['read']:>9,}  loaded {f['loaded']:>9,}  removed {f['removed']}")
print("Rules:", report["rules"])
answer = QueryEngine(os.path.join(args.out, "clinical.db")).count(RESEARCH)
print("Research question:", answer.get("count", answer.get("message")))
if not args.no_serve:
    serve(args.out, args.host, args.port, args.demo)
