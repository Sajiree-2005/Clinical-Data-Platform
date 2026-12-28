"""Second opinion: answer the research question straight from the raw CSVs, sharing no pipeline code."""
import csv, sys
from datetime import date

def answer(folder):
    def rows(name):
        with open(f"{folder}/{name}.csv", newline="", encoding="utf-8-sig") as handle:
            yield from csv.DictReader(handle)

    born = {r["Id"]: date.fromisoformat(r["BIRTHDATE"]) for r in rows("patients")}
    diabetic = {r["PATIENT"] for r in rows("conditions") if r["CODE"] == "44054006"}
    first = {}
    for r in rows("medications"):
        if "metformin" in r["DESCRIPTION"].lower():
            day = r["START"][:10]
            first[r["PATIENT"]] = min(day, first.get(r["PATIENT"], day))
    def adult(p):
        d, b = date.fromisoformat(first[p]), born[p]
        return d.year - b.year - ((d.month, d.day) < (b.month, b.day)) >= 18
    hits = {r["PATIENT"] for r in rows("observations")
            if r["CODE"] == "4548-4" and r["PATIENT"] in first and r["DATE"][:10] > first[r["PATIENT"]]
            and float(r["VALUE"]) > 5.7}
    return sum(1 for p in hits & diabetic if p in born and adult(p))

if __name__ == "__main__":
    print(answer(sys.argv[1]))
