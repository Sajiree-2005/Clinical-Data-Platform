"""Ingest four CSVs into one de-identified SQLite store. Every removed row is logged."""
import csv, hashlib, hmac, json, os, re, secrets, sqlite3
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from .drugs import generic

HBA1C, METFORMIN = "4548-4", "metformin"
STAMP = re.compile(r"\d{4}-\d\d-\d\d(T\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)?)?$")
FILES = {"patients": ["Id","BIRTHDATE"], "conditions": ["START","PATIENT","CODE"],
         "medications": ["START","PATIENT","CODE","DESCRIPTION"], "observations": ["DATE","PATIENT","CODE","VALUE"]}
UNIT_ALIASES = {"[iU]/L": "U/L"}
SCHEMA = """
CREATE TABLE patients(pid TEXT PRIMARY KEY, name_id, address_id, ssn_id, drivers_id, passport_id, gender, deceased);
CREATE TABLE conditions(pid, code, name, start, stop);
CREATE TABLE medications(pid, code, drug, start, stop);
CREATE TABLE observations(pid, code, name, date, num REAL, text, unit, file_line INT);
CREATE TABLE drug_first(pid, drug, first_date, age INT);
"""

def load_key() -> bytes:
    if os.environ.get("PSEUDO_KEY"):
        return os.environ["PSEUDO_KEY"].encode()
    path = Path(".pseudokey")
    if not path.exists():
        path.touch(mode=0o600); path.write_text(secrets.token_hex(32))
    return path.read_text().strip().encode()

def parse_day(value: str) -> date:
    """Calendar date exactly as written; no timezone conversion."""
    if not STAMP.match(value):
        raise ValueError(value)
    day = date.fromisoformat(value[:10])
    if not 1880 <= day.year or day > date.today():
        raise ValueError(value)
    return day

def age_on(born: date, day: date) -> int:
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))

class Build:
    def __init__(self, folder, out, shift=True, key=None):
        self.folder, self.out, self.shift = Path(folder), Path(out), shift
        self.key = key or load_key()
        self.rejects, self.rules, self.read = [], Counter(), Counter()
        self.patients, self.identifiers = {}, set()
        self.progress = lambda stage: None

    def token(self, prefix, value):
        if not value: return None
        digest = hmac.new(self.key, f"{prefix}:{value}".encode(), hashlib.sha256).hexdigest()
        return f"{prefix}-{digest[:16]}"

    def rows(self, name):
        """Yield (line, row) after the checks common to all files."""
        with open(self.folder / f"{name}.csv", newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            missing = set(FILES[name]) - set(reader.fieldnames or [])
            if missing:
                raise SystemExit(f"{name}.csv is missing columns: {sorted(missing)}")
            seen = set()
            for row in reader:
                line = reader.line_num
                self.read[name] += 1
                mark = hashlib.blake2b(repr(list(row.values())).encode(), digest_size=16).digest()
                if mark in seen: self.reject(name, line, "exact_duplicate")
                elif None in row or None in row.values(): self.reject(name, line, "wrong_column_count")
                elif any(not row[c].strip() for c in FILES[name]): self.reject(name, line, "blank_required_field")
                else: yield line, row
                seen.add(mark)

    def reject(self, name, line, reason):
        self.rejects.append((name, line, reason))

    def load_patients(self, db):
        for line, r in self.rows("patients"):
            try:
                born = parse_day(r["BIRTHDATE"])
                died = parse_day(r["DEATHDATE"]) if r.get("DEATHDATE") else None
                if died and died < born: raise ValueError
            except ValueError:
                self.reject("patients", line, "impossible_date"); continue
            raw = r["Id"]
            if raw in self.patients:
                self.reject("patients", line, "conflicting_patient_id"); continue
            offset = 0
            if self.shift:
                offset = int(self.token("S", raw)[2:], 16) % 730 - 365 or 365
            pid = self.token("P", raw)
            self.patients[raw] = (pid, born, died, timedelta(days=offset))
            name = " ".join(filter(None, (r.get("FIRST"), r.get("LAST"))))
            self.identifiers.update(v for v in (raw, name, r.get("SSN"), r.get("DRIVERS"), r.get("PASSPORT"),
                r.get("FIRST"), r.get("LAST"), r.get("MAIDEN"), r.get("ADDRESS")) if v and len(v) > 3)
            db.execute("INSERT INTO patients VALUES(?,?,?,?,?,?,?,?)", (pid, self.token("N", name),
                self.token("A", r.get("ADDRESS")), self.token("SSN", r.get("SSN")), self.token("DL", r.get("DRIVERS")),
                self.token("PP", r.get("PASSPORT")), r.get("GENDER"), int(bool(died))))

    def events(self, name, date_col):
        """Rows that belong to a known patient and carry believable dates."""
        for line, r in self.rows(name):
            patient = self.patients.get(r["PATIENT"])
            if not patient:
                self.reject(name, line, "unknown_patient"); continue
            pid, born, died, delta = patient
            try:
                start = parse_day(r[date_col])
                stop = parse_day(r["STOP"]) if r.get("STOP") else None
            except ValueError:
                self.reject(name, line, "impossible_date"); continue
            if start < born: self.reject(name, line, "before_birth"); continue
            if stop and stop < start:
                stop = None; self.rules[f"{name}_stop_before_start_blanked"] += 1
            if died and start > died: self.rules["kept_dated_after_death"] += 1
            if "STOP" in r and not r["STOP"]: self.rules[f"{name}_blank_stop_kept_as_ongoing"] += 1
            yield line, r, pid, born, start, (start + delta).isoformat(), (stop + delta).isoformat() if stop else None

    def normalise_lab(self, code, value, unit):
        if unit in UNIT_ALIASES:
            self.rules["unit_alias_iU_to_U"] += 1; unit = UNIT_ALIASES[unit]
        if code == HBA1C:
            if unit == "mmol/mol":
                value, unit = round(value * 0.09148 + 2.152, 2), "%"; self.rules["hba1c_mmol_mol_converted"] += 1
            if unit != "%": return None, "unsupported_unit"
            if not 2 <= value <= 20: return None, "implausible_value"
        elif code == "10834-0" and unit == "g/L":
            # Values near 3 are physiologically g/dL: the label is wrong, not the number.
            if value < 10: self.rules["globulin_mislabelled_g_L_relabelled"] += 1
            else: value /= 10; self.rules["globulin_g_L_converted"] += 1
            unit = "g/dL"
        elif code == "33914-3" and unit == "mL/min":
            unit = "mL/min/{1.73_m2}"; self.rules["egfr_unit_label_unified"] += 1
        return (value, unit), None

    def load_events(self, db):
        for _, r, pid, _, _, start, stop in self.events("conditions", "START"):
            db.execute("INSERT INTO conditions VALUES(?,?,?,?,?)", (pid, r["CODE"], r.get("DESCRIPTION"), start, stop))
        first = {}
        for _, r, pid, born, true_start, start, stop in self.events("medications", "START"):
            drug = generic(r["DESCRIPTION"])
            db.execute("INSERT INTO medications VALUES(?,?,?,?,?)", (pid, r["CODE"], drug, start, stop))
            for part in drug.split(" / "):
                if (pid, part) not in first or start < first[pid, part][0]:
                    first[pid, part] = (start, age_on(born, true_start))  # age uses unshifted dates
        db.executemany("INSERT INTO drug_first VALUES(?,?,?,?)", ((*k, *v) for k, v in first.items()))
        for line, r, pid, _, _, day, _ in self.events("observations", "DATE"):
            num, text, unit = None, None, r.get("UNITS") or ""
            if r.get("TYPE") == "text" and r["CODE"] != HBA1C:
                text = r["VALUE"]
            else:
                try:
                    num = float(r["VALUE"])
                    if not -1e12 < num < 1e12: raise ValueError
                except ValueError:
                    self.reject("observations", line, "not_a_number"); continue
                fixed, reason = self.normalise_lab(r["CODE"], num, unit)
                if reason: self.reject("observations", line, reason); continue
                num, unit = fixed
            db.execute("INSERT INTO observations VALUES(?,?,?,?,?,?,?,?)",
                       (pid, r["CODE"], r.get("DESCRIPTION"), day, num, text, unit, line))

    def enforce_one_unit(self, db):
        """Any lab still carrying two units keeps the commonest; the rest are rejected, never guessed."""
        usage = db.execute("SELECT code, unit, COUNT(*) FROM observations WHERE num IS NOT NULL "
                           "GROUP BY code, unit ORDER BY code, COUNT(*) DESC").fetchall()
        kept = {}
        for code, unit, _ in usage:
            if kept.setdefault(code, unit) != unit:
                where = "code=? AND unit=? AND num IS NOT NULL"
                for (line,) in db.execute(f"SELECT file_line FROM observations WHERE {where}", (code, unit)):
                    self.reject("observations", line, "conflicting_unit")
                db.execute(f"DELETE FROM observations WHERE {where}", (code, unit))

    def leak_scan(self, db):
        """Fail the build if any raw identifier survives in any stored text value."""
        for table, in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
            for column in [c[1] for c in db.execute(f"PRAGMA table_info({table})")]:
                for value, in db.execute(f"SELECT DISTINCT {column} FROM {table} WHERE typeof({column})='text'"):
                    if value in self.identifiers:
                        raise RuntimeError(f"Identifier leak in {table}.{column}; build aborted")

    def run(self):
        self.out.mkdir(parents=True, exist_ok=True)
        target, temp = self.out / "clinical.db", self.out / "building.db"
        temp.unlink(missing_ok=True); target.unlink(missing_ok=True)
        db = sqlite3.connect(temp)
        try:
            db.executescript(SCHEMA)
            self.progress("Replacing identities"); self.load_patients(db)
            self.progress("Cleaning diagnoses, prescriptions and lab results"); self.load_events(db)
            self.progress("Checking units"); self.enforce_one_unit(db)
            db.executescript("CREATE INDEX o ON observations(code,num); CREATE INDEX c ON conditions(code);"
                             "CREATE INDEX d ON drug_first(drug);")
            self.progress("Scanning for leaked identifiers"); self.leak_scan(db)
            db.commit()
            loaded = {n: db.execute(f"SELECT COUNT(*) FROM {n}").fetchone()[0] for n in FILES}
        except BaseException:
            db.close(); temp.unlink(missing_ok=True); raise
        db.close(); temp.replace(target)
        removed = Counter((n, why) for n, _, why in self.rejects)
        report = {"files": {n: {"read": self.read[n], "loaded": loaded[n],
                                "removed": {w: c for (f, w), c in removed.items() if f == n}} for n in FILES},
                  "rules": dict(self.rules), "dates_shifted": self.shift, "leak_scan": "passed"}
        for n, f in report["files"].items():
            assert f["read"] == f["loaded"] + sum(f["removed"].values()), f"{n}: row ledger does not balance"
        (self.out / "report.json").write_text(json.dumps(report, indent=2))
        with open(self.out / "rejects.csv", "w", newline="") as handle:
            writer = csv.writer(handle); writer.writerow(["file","line","reason"]); writer.writerows(self.rejects)
        return report
