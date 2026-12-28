import csv, json, sqlite3, tempfile, unittest
from pathlib import Path
from clinical.demo import write_demo
from clinical.pipeline import Build
from clinical.query import QueryEngine, RESEARCH

def add(folder, name, row):
    with open(folder / f"{name}.csv", "a", newline="") as handle:
        csv.writer(handle).writerow(row)

class BadInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); root = Path(cls.tmp.name)
        cls.data = root / "data"; write_demo(cls.data, n=600)
        p = "demo-patient-0001"
        def lab(day, who, value, unit): add(cls.data, "observations", [day, who, "4548-4", "A1c", value, unit, "numeric"])
        lab("2019-01-01", p, 53, "mmol/mol")           # wrong unit, convertible
        lab("2019-01-02", p, 7, "mg/dL")               # wrong unit, meaningless
        lab("2019-02-30", p, 6, "%")                   # impossible date
        lab("2019-01-03", "ghost", 6, "%")             # unknown patient
        lab("2019-01-04", p, 600, "%")                 # impossible value
        cls.report = Build(cls.data, root / "a", key=b"k").run()
        Build(cls.data, root / "b", shift=False, key=b"k").run()
        cls.root = root

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def engine(self, name="a"):
        engine = QueryEngine(self.root / name / "clinical.db")
        self.addCleanup(engine.db.close)
        return engine

    def test_bad_rows_are_logged(self):
        removed = self.report["files"]["observations"]["removed"]
        for reason in ("unsupported_unit", "impossible_date", "unknown_patient", "implausible_value"):
            self.assertEqual(removed[reason], 1, reason)
        self.assertEqual(self.report["rules"]["hba1c_mmol_mol_converted"], 1)

    def test_date_shift_keeps_the_answer(self):
        self.assertEqual(self.engine("a").count(RESEARCH), self.engine("b").count(RESEARCH))

    def test_single_patient_query_is_refused(self):
        self.assertFalse(self.engine().count([{"kind": "lab", "code": "4548-4", "op": "=", "value": 53}])["released"])

    def test_differencing_is_refused(self):
        engine = self.engine()
        values = [r[0] for r in engine.db.execute(
            "SELECT MAX(num) FROM observations WHERE code='4548-4' GROUP BY pid ORDER BY 1 DESC")]
        above = lambda v: [{"kind": "lab", "code": "4548-4", "op": ">=", "value": v}]
        wide = next(v for i, v in enumerate(values) if i >= 100)
        near = next(v for v in values if v > wide and 0 < sum(wide <= x < v for x in values))
        self.assertTrue(engine.count(above(wide))["released"])
        gap = sum(wide <= x < near for x in values)
        self.assertEqual(engine.count(above(near))["released"], gap >= 10)

    def test_injection_and_unknown_fields_rejected(self):
        for bad in ([{"kind": "lab", "code": "4548-4", "op": ">0 OR 1=1 --", "value": 1}],
                    [{"kind": "diagnosis", "code": "1", "show_rows": True}], []):
            with self.assertRaises(ValueError): self.engine().count(bad)

    def test_no_identifiers_in_outputs(self):
        for path in (self.root / "a").iterdir():
            blob = path.read_bytes()
            for secret in (b"demo-patient", b"Testfirst", b"Example Street", b"000-00-"):
                self.assertNotIn(secret, blob, path.name)

if __name__ == "__main__": unittest.main()
