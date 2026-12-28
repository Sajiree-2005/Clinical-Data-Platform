"""Generated sample cohort for quick trials and tests. Contains no dataset rows."""
import csv, random
from pathlib import Path

def write_demo(folder, n=5000, seed=7):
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
        for code, name, share, drug in (("59621000","Hypertension",.45,"lisinopril 10 MG Oral Tablet"),
                                        ("15777000","Prediabetes",.3,"Simvastatin 20 MG Oral Tablet")):
            if rng.random() < share:
                rows["conditions"].append(["2015-01-12", "", pid, code, name])
                if rng.random() < .7:
                    rows["medications"].append([f"{rng.randint(2015,2018)}-02-01T08:00:00Z", "", pid, "0", drug])
        rows["observations"].append(["2019-03-01T09:00:00Z", pid, "2339-0", "Glucose", rng.randint(65,210), "mg/dL", "numeric"])
        for year in (2016, 2018, 2019):
            rows["observations"].append([f"{year}-06-20T09:00:00Z", pid, "4548-4", "Hemoglobin A1c",
                                         round(rng.uniform(4.5, 8.5), 1), "%", "numeric"])
    for name, header in tables.items():
        with open(folder / f"{name}.csv", "w", newline="") as handle:
            csv.writer(handle).writerows([header, *rows[name]])
