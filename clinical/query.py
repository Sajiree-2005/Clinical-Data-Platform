"""Closed query language (no SQL from users) with small-count and differencing protection."""
import sqlite3, threading

MIN_COUNT = 10
REFUSAL = ("Not released. This result, or its difference from the whole dataset or an earlier answer, "
           "would describe fewer than 10 people.")
OPS = {">", ">=", "<", "<=", "="}
RESEARCH = [{"kind": "diagnosis", "code": "44054006"},
            {"kind": "drug", "name": "metformin", "min_age": 18},
            {"kind": "lab", "code": "4548-4", "op": ">", "value": 5.7, "after_drug": "metformin"}]

def compile_filter(f):
    """Return (SELECT of matching pids, parameters). Raises ValueError on anything unexpected."""
    allowed = {"diagnosis": {"code"}, "drug": {"name","min_age"}, "lab": {"code","op","value","after_drug"},
               "gender": {"value"}}
    if not isinstance(f, dict) or f.get("kind") not in allowed or set(f) - allowed[f["kind"]] - {"kind"}:
        raise ValueError("Unknown filter or field")
    kind = f["kind"]
    if kind == "diagnosis":
        return "SELECT pid FROM conditions WHERE code=?", [str(f["code"])]
    if kind == "gender":
        return "SELECT pid FROM patients WHERE gender=?", [str(f["value"])]
    if kind == "drug":
        return "SELECT pid FROM drug_first WHERE drug=? AND age>=?", [str(f["name"]).lower(), int(f.get("min_age", 0))]
    if f.get("op") not in OPS:
        raise ValueError("Unknown comparison")
    params = [str(f["code"]), float(f["value"])]
    if not f.get("after_drug"):
        return f"SELECT pid FROM observations WHERE code=? AND num{f['op']}?", params
    return (f"SELECT o.pid FROM observations o JOIN drug_first d ON d.pid=o.pid AND d.drug=? "
            f"WHERE o.code=? AND o.num{f['op']}? AND o.date>d.first_date",
            [str(f["after_drug"]).lower(), *params])

class QueryEngine:
    def __init__(self, path):
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
        self.total = self.db.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        self.released, self.lock = [], threading.Lock()

    def count(self, filters):
        if not isinstance(filters, list) or not 1 <= len(filters) <= 5:
            raise ValueError("Send between 1 and 5 filters")
        parts, params = zip(*(compile_filter(f) for f in filters))
        sql = "SELECT pid FROM patients" + "".join(f" INTERSECT SELECT pid FROM ({p})" for p in parts)
        with self.lock:
            cohort = frozenset(r[0] for r in self.db.execute(sql, [x for p in params for x in p]))
            n = len(cohort)
            risky = n < MIN_COUNT or 0 < self.total - n < MIN_COUNT
            # Overlap guard: nested cohorts that differ by 1-9 people expose those people by subtraction.
            for earlier in self.released:
                nested = cohort < earlier or earlier < cohort
                risky = risky or (nested and abs(n - len(earlier)) < MIN_COUNT)
            if risky:
                return {"released": False, "message": REFUSAL}
            if cohort not in self.released:
                self.released.append(cohort)
            return {"released": True, "count": n}

    def options(self):
        """Choices for the UI. Only items shared by 10+ patients, and no counts."""
        def pick(sql):
            return [list(r) for r in self.db.execute(sql + f" HAVING COUNT(DISTINCT pid)>={MIN_COUNT} ORDER BY 2")]
        return {"diagnoses": pick("SELECT code, MIN(name) FROM conditions GROUP BY code"),
                "drugs": pick("SELECT drug, drug FROM drug_first GROUP BY drug"),
                "labs": pick("SELECT code, MIN(name)||' ('||MIN(unit)||')' FROM observations "
                             "WHERE num IS NOT NULL GROUP BY code")}
    def close(self):
        """Close the SQLite database connection."""
        if self.db:
            self.db.close()
            self.db = None