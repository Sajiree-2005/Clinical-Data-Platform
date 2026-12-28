# Cohort desk
A private, queryable dataset from four clinical CSVs. Python 3.10+, no packages to install.

    python run.py --data path/to/coherent-clinical-data-csv

Open http://localhost:8000. Outputs go to `out/`: `clinical.db`, `report.json`, `rejects.csv`.

| Task | Command |
|---|---|
| Bad input tests | `python -m unittest discover -s tests -t . -v` |
| Independent check of the answer | `python verify.py path/to/data` |
| Demo without the dataset | `python run.py --demo` |
| Build only | add `--no-serve` |

## API
`POST /api/count` with `{"filters": [...]}` (1 to 5, combined with AND):
`{"kind":"diagnosis","code":"44054006"}`, `{"kind":"drug","name":"metformin","min_age":18}`,
`{"kind":"lab","code":"4548-4","op":">","value":5.7,"after_drug":"metformin"}`, `{"kind":"gender","value":"F"}`.

## Deploy (invented patients only)
- **Render:** New > Blueprint > choose this repository. `render.yaml` does the rest.
- **Vercel:** Add New > Project > import, framework "Other", no settings, Deploy.

Prefer Render: the overlap guard keeps its memory in one running process, which serverless does not guarantee.

`.pseudokey` is created on first run and keeps tokens stable. Never commit it (already ignored).
Design, limits and AI log: `docs/proposal.pdf`.

Data: Coherent Data Set, MITRE, CC BY 4.0. Not included here.
