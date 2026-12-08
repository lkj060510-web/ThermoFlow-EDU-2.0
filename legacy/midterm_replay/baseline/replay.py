"""Run the preserved regression engine with isolated output and compare saved results."""
import argparse
import csv
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("workspace", type=Path)
parser.add_argument("--representative", action="store_true")
parser.add_argument("--start", type=int)
parser.add_argument("--stop", type=int)
args = parser.parse_args()
root = args.workspace.resolve()
stage = root / "ThermoFlow_EDU_Stage4_Final_Enhancement"
script = stage / "05_Fill_Completion_Logic/regression.py"
sys.path[:0] = [str(script.parent)]
# The preserved prefix defines the engine without reaching the original output writes.
source = script.read_text(encoding="utf-8")
prefix, separator, _ = source.partition("\nwith (prior/")
assert separator and 'write(here/' not in prefix
scope = {"__file__": str(script)}
exec(compile(prefix, str(script), "exec"), scope)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def dump(path, rows):
    if rows:
        with path.open("w", encoding="utf-8", newline="") as stream:
            fields = list(dict.fromkeys(key for row in rows for key in row))
            writer = csv.DictWriter(stream, fields)
            writer.writeheader()
            writer.writerows(rows)


def matching(old, new):
    if old == "":
        return new is None or new == ""
    if isinstance(new, bool):
        return old == str(new)
    if isinstance(new, (float, int)):
        return math.isclose(float(old), float(new), rel_tol=1e-8, abs_tol=1e-8)
    return old == str(new)


normal = read(script.parent / "matrix.csv")
faults = read(stage / "06_Integrated_Regression/faults.csv")
assert len(normal) == 24 and len(faults) == 20
tag = f"shard-{args.start}-{args.stop}" if args.start is not None else "complete"
out = here / "results" / ("representative" if args.representative else tag)
out.mkdir(parents=True, exist_ok=True)
selected = {"g200_t45_q25_stock225", "g200_t45_q1_stock65"}
cases = [(row["id"], row, None) for row in normal if not args.representative or row["id"] in selected]
if not args.representative:
    cases += [(row["case"], row, row["case"]) for row in faults]
cases = cases[args.start:args.stop]
results, differences = [], []
for case, old, fault in cases:
    params = [int(old[key]) for key in ("gap_um", "target_C", "q_uL_min", "initial_uL")]
    runner = scope["scope"]["run"]
    new, trace, events, frames = runner(*params, fault) if fault else runner(*params)
    for name, data in (("trace", trace), ("events", events), ("vision", frames)):
        dump(out / f"{case}_{name}.csv", data)
    ignore = {"vision_median_ms"}  # timing is machine dependent
    differing = [key for key in new.keys() & old.keys() - ignore if not matching(old[key], new[key])]
    differences.extend({"case": case, "metric": key, "stored": old[key], "rerun": new[key]} for key in sorted(differing))
    results.append(dict(case_id=case, match=not differing, differing_fields=";".join(sorted(differing)), **new))
    print(case, "match" if not differing else ",".join(sorted(differing)), flush=True)
    dump(out / "summary.csv", results)
    dump(out / "differences.csv", differences)
metadata = dict(count=len(results), matched=sum(row["match"] for row in results),
                source_sha256=hashlib.sha256(script.read_bytes()).hexdigest(), python=sys.version.split()[0],
                numpy=sys.modules["numpy"].__version__, opencv=sys.modules["cv2"].__version__)
(out / "run.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
print(json.dumps(metadata))
