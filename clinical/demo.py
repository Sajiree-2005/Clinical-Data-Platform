"""Invented patients for the hosted demo and tests. Contains no dataset rows."""
import csv, random
from pathlib import Path

def write_demo(folder, n=600, seed=7):
    folder, rng = Path(folder), random.Random(seed)
    folder.mkdir(parents=True, exist_ok=True)
    tables = {"patients": ["Id","BIRTHDATE","DEATHDATE","SSN","FIRST","LAST","ADDRESS","GENDER"],
        "conditions": ["START","STOP","PATIENT","CODE","DESCRIPTION"],
        "medications": ["START","STOP","PATIENT","CODE","DESCRIPTION"],
        "observations": ["DATE","PATIENT","CODE","DESCRIPTION","VALUE","UNITS","TYPE"]}
    rows = {name: [] for name in tables}
    for i in range(n):
        pid = f"demo-patient-{i:04d}"
        rows["patients"].append([pid, f"{rng.randint(1945,1998)}-{rng.randint(1,12):02d}-15", "", f"000-00-{i:04d}",
                                 f"Testfirst{i}", f"Testlast{i}", f"{i} Example Street", rng.choice("MF")])
        if rng.random() < .4:
            rows["conditions"].append(["2016-03-01", "", pid, "44054006", "Diabetes"])
        if rng.random() < .35:
            rows["medications"].append(["2017-05-10T08:00:00Z", "", pid, "860975",
                                        "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet"])
        for year in (2016, 2018, 2019):
            rows["observations"].append([f"{year}-06-20T09:00:00Z", pid, "4548-4", "Hemoglobin A1c",
                                         round(rng.uniform(4.5, 8.5), 1), "%", "numeric"])
    for name, header in tables.items():
        with open(folder / f"{name}.csv", "w", newline="") as handle:
            csv.writer(handle).writerows([header, *rows[name]])
