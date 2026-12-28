"""Feed the pipeline deliberately bad input and report what it did. Runs on generated data."""
import csv, os, tempfile
from pathlib import Path
from .demo import write_demo
from .pipeline import Build
from .query import QueryEngine

BAD = [("HbA1c sent as 53 mmol/mol", ["2019-01-01",0,53,"mmol/mol"], "rule", "hba1c_mmol_mol_converted", "Converted to %"),
       ("HbA1c sent in mg/dL", ["2019-01-02",0,7,"mg/dL"], "reject", "unsupported_unit", "Rejected: unit cannot be converted"),
       ("Test dated 30 February", ["2019-02-30",0,6,"%"], "reject", "impossible_date", "Rejected: no such date"),
       ("Result for a patient who does not exist", ["2019-01-03",1,6,"%"], "reject", "unknown_patient", "Rejected: unknown patient"),
       ("HbA1c of 600%", ["2019-01-04",0,600,"%"], "reject", "implausible_value", "Rejected: not physically plausible")]

def run():
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data"; write_demo(data, n=300)
        with open(data / "observations.csv", "a", newline="") as handle:
            for _, (day, ghost, value, unit), *_ in BAD:
                csv.writer(handle).writerow([day, "nobody" if ghost else "demo-patient-0001", "4548-4", "A1c", value, unit, "numeric"])
        report = Build(data, Path(tmp) / "out", key=os.urandom(32)).run()
        results = [{"input": label, "response": text, "passed": (report["rules"] if kind == "rule"
                    else report["files"]["observations"]["removed"]).get(name) == 1} for label, _, kind, name, text in BAD]
        engine = QueryEngine(Path(tmp) / "out" / "clinical.db")
        single = engine.count([{"kind": "lab", "code": "4548-4", "op": "=", "value": 53}])
        results.append({"input": "Query aimed at one person", "response": "Refused: fewer than 10", "passed": not single["released"]})
        try:
            engine.count([{"kind": "lab", "code": "4548-4", "op": "> 0 OR 1=1 --", "value": 1}]); blocked = False
        except ValueError:
            blocked = True
        results.append({"input": "SQL hidden in a query field", "response": "Refused: not a known comparison", "passed": blocked})
        engine.db.close()
        return results
