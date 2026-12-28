# Cohort desk
Turns four raw clinical CSVs into a private dataset you can query. Python 3.10 or newer, nothing to install.

## Run it
1. Check Python: `python --version` (on some machines the command is `python3`).
2. Unzip this project and open a terminal in its folder (the one holding `run.py`).
3. Start it: `python run.py`, then open http://localhost:8000.
4. On **Load data**, drop `coherent-clinical-data-csv.zip`, or explore the sample cohort.

From the command line instead:

    python run.py --data path/to/coherent-clinical-data-csv

This prints the row ledger and the study answer, writes `out/clinical.db`, `out/report.json` and `out/rejects.csv`, and starts the app. Add `--no-serve` to stop after building.

| Check | Command |
|---|---|
| Bad input tests | `python -m unittest discover -s tests -t . -v` |
| Independent count from raw files | `python verify.py path/to/data` |

Port busy? `python run.py --port 8001`.

## Deploy
**Render (recommended, supports uploads):** push to GitHub, then on render.com choose New, Blueprint, select the repository and Apply.
The free plan sleeps when idle and has a slow CPU, so the first visit and a full-size upload take much longer than on your laptop.

**Vercel (sample cohort only):** Add New, Project, import the repository, framework "Other", Deploy.
Vercel limits request size, so uploads are switched off there.

## Security notes
Upload synthetic data only: there is no login. Raw uploads are deleted after each build and results expire after 30 minutes.
`.pseudokey` keeps command-line tokens stable between runs. It is git-ignored; never commit it.

## API
`POST /api/count` with `{"filters":[...]}` (1 to 5, combined with AND):
`{"kind":"diagnosis","code":"44054006"}`, `{"kind":"drug","name":"metformin","min_age":18}`,
`{"kind":"lab","code":"4548-4","op":">","value":5.7,"after_drug":"metformin"}`, `{"kind":"gender","value":"F"}`.

Design, limits and AI log: `docs/proposal.pdf`. Data: Coherent Data Set, MITRE, CC BY 4.0, not included.
