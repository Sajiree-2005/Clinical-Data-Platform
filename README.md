# Cohort Desk — Clinical Data Processing & Research Platform

A lightweight clinical data platform that transforms raw healthcare datasets into structured, de-identified, and queryable patient cohorts. It combines data validation, clinical normalization, privacy safeguards, and cohort-level analysis to make clinical datasets easier to explore and evaluate.

[Live Demo](https://clinical-data-platform-rcj4.onrender.com/)

![Screenshot of Cohort Desk Website](image.png)

---

## Overview

Clinical datasets often contain inconsistencies, duplicate records, missing values, incompatible measurement units, and sensitive patient information. Working directly with raw records can make analysis difficult and introduce privacy and data-quality risks.

**Cohort Desk** addresses these challenges through a structured processing pipeline that validates clinical records, standardizes relevant information, replaces direct patient identifiers with pseudonymous identifiers, and stores the resulting data in SQLite.

The platform provides an interactive interface for exploring clinical datasets, defining cohort filters, reviewing data-quality decisions, and obtaining privacy-protected aggregate counts without exposing individual patient records.

It also includes an independent verification mechanism to check the consistency of research results against the original CSV files.

## Key Features

### 1. Clinical Data Ingestion

- Supports four clinical CSV files: patients, conditions, medications, and observations.
- Accepts datasets through ZIP uploads.
- Validates required columns and record structures.
- Detects duplicate records, missing required fields, malformed rows, and invalid patient references.
- Maintains a row-level processing ledger to track loaded and rejected records.

### 2. Data Cleaning and Normalization

- Validates clinical dates and rejects impossible or inconsistent records.
- Standardizes medication descriptions into generic ingredient names.
- Normalizes laboratory measurement units.
- Converts supported HbA1c measurements from mmol/mol to percentage.
- Handles inconsistent laboratory unit labels through explicit normalization rules.
- Rejects unsupported units and implausible numerical values rather than making unsupported assumptions.

### 3. Privacy and De-identification

- Replaces patient identifiers with deterministic HMAC-based pseudonymous identifiers.
- Tokenizes available direct identifiers, including names and identifying information.
- Supports consistent patient references across clinical records.
- Applies date shifting to reduce exposure of original patient timelines while preserving relative date relationships.
- Performs a final scan to detect surviving raw identifiers in the generated database.
- Aborts processing if an identifier leak is detected.

### 4. Cohort Querying

- Provides an interactive interface for constructing clinical cohort filters.
- Supports diagnosis, medication, age, gender, and laboratory-result conditions.
- Allows multiple filters to be combined using AND logic.
- Supports laboratory comparisons such as greater than, less than, and equal to.
- Supports temporal filtering of laboratory observations occurring after medication initiation.
- Uses a predefined clinical research question that can be loaded directly into the query interface.

### 5. Privacy-Preserving Query Results

- Enforces a minimum cohort size of 10 patients.
- Refuses queries that could expose very small groups.
- Implements differencing protection to prevent disclosure through comparisons between overlapping cohort queries.
- Uses a closed query language with parameterized SQL rather than accepting arbitrary SQL from users.

### 6. Data Quality and Transparency

- Displays the number of records read, successfully loaded, and rejected for each dataset.
- Reports rejection reasons, including duplicate records, invalid dates, unknown patients, and unsupported measurements.
- Displays normalization and correction rules applied during processing.
- Maintains a structured JSON processing report and a CSV rejection log.

### 7. Independent Verification and Testing

- Independently calculates the predefined research result directly from the original CSV files.
- Compares the independently calculated result with the processed database result.
- Includes built-in checks for invalid records, unsupported units, implausible values, and unknown patients.
- Tests SQL injection resistance and small-cohort query restrictions.
- Includes automated unit tests for critical data-processing and privacy safeguards.

---

## Application Interface

The platform is organized into four main sections:

| Section        | Purpose                                                                          |
| -------------- | -------------------------------------------------------------------------------- |
| Load Data      | Upload a clinical dataset ZIP or explore the generated sample cohort.            |
| Ask a Question | Configure clinical filters and calculate aggregate patient counts.               |
| Data Quality   | Review record processing, rejected rows, and normalization rules.                |
| Break It       | Run built-in validation and security checks against deliberately invalid inputs. |

---

## System Architecture

The application follows a lightweight, modular architecture built around a clinical data-processing pipeline.

```text
             Clinical CSV Files
                     |
                     v
              Data Ingestion
                     |
                     v
             Schema Validation
                     |
                     v
          Data Cleaning & Normalization
                     |
                     v
              De-identification
                     |
                     v
            Identifier Leak Scan
                     |
                     v
              SQLite Database
                     |
          +----------+----------+
          |                     |
          v                     v
     Cohort Querying       Data Quality
          |                     |
          v                     v
    Privacy Checks       Processing Report
          |
          v
    Aggregate Results
          |
          v
     Web Interface
```

### Processing Workflow

1. The user uploads a ZIP containing the four required clinical CSV files or selects the generated sample cohort.
2. The ingestion module validates the file structure and required columns.
3. The processing pipeline checks records for duplicates, missing fields, invalid dates, and unknown patient references.
4. Patient identifiers are replaced with pseudonymous tokens, and dates are shifted consistently.
5. Clinical records are normalized, including medication names and supported laboratory measurements.
6. The pipeline scans the resulting database for surviving direct identifiers.
7. Validated records are stored in an SQLite database, while processing statistics and rejected records are written to separate reports.
8. The query engine processes cohort filters and applies minimum-group-size and differencing protections.
9. The application displays aggregate results and data-quality information.

---

## Technology Stack

| Technology         | Purpose                                           |
| ------------------ | ------------------------------------------------- |
| Python 3.10+       | Core application and processing logic             |
| SQLite             | Structured storage for processed clinical records |
| HTML               | Web application interface                         |
| CSS                | Interface styling and layout                      |
| JavaScript         | Interactive frontend and API communication        |
| Python HTTP Server | Lightweight backend and API endpoints             |
| HMAC-SHA256        | Pseudonymous identifier generation                |
| Python unittest    | Automated testing                                 |

**External dependencies:** None. The application uses Python's standard library.

---

## Project Structure

```text
Clinical-Data-Platform/
│
├── api/
│   └── index.py
│
├── clinical/
│   ├── __init__.py
│   ├── demo.py
│   ├── drugs.py
│   ├── pipeline.py
│   ├── query.py
│   ├── selftest.py
│   ├── server.py
│   └── sessions.py
│
├── web/
│   └── index.html
│
├── tests/
│   ├── __init__.py
│   └── test_bad_inputs.py
│
├── docs/
│   ├── proposal.pdf
│   └── SUBMISSION.md
│
├── run.py
├── verify.py
├── requirements.txt
├── render.yaml
├── vercel.json
├── .gitignore
└── README.md
```

### Core Modules

- **pipeline.py:** Handles clinical data ingestion, validation, normalization, pseudonymization, and SQLite database creation.
- **query.py:** Implements cohort filtering, aggregate counting, and privacy-preserving query restrictions.
- **sessions.py:** Manages uploaded datasets, background processing, temporary storage, and session expiration.
- **server.py:** Provides the HTTP server and application API endpoints.
- **drugs.py:** Normalizes medication descriptions into generic ingredient names.
- **selftest.py:** Runs built-in data-quality and security checks.
- **demo.py:** Generates synthetic clinical datasets for exploration and testing.
- **verify.py:** Independently calculates the predefined research result from raw CSV files.
- **web/index.html:** Contains the interactive application interface.

---

## Getting Started

### Prerequisites

- Python 3.10 or higher
- Git
- VS Code or another code editor (optional)

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Clinical-Data-Platform
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Windows (Git Bash):**

```bash
source venv/Scripts/activate
```

**Windows (PowerShell):**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

No additional packages are required.

### 4. Start the Application

```bash
python run.py
```

The application generates a sample clinical cohort automatically when no dataset is specified.

Open the application at:

**http://localhost:8000**

### 5. Run with a Custom Dataset

Prepare a folder containing the four required CSV files:

```text
clinical-data/
├── patients.csv
├── conditions.csv
├── medications.csv
└── observations.csv
```

Run:

```bash
python run.py --data ./clinical-data
```

To process the dataset and generate reports without starting the web server:

```bash
python run.py --data ./clinical-data --no-serve
```

### 6. Run Automated Tests

```bash
python -m unittest discover -s tests -t . -v
```

### 7. Independently Verify the Research Result

```bash
python verify.py ./clinical-data
```

This calculates the predefined research result directly from the raw CSV files, independently of the main processing pipeline.

---

## Dataset Requirements

Cohort Desk expects four CSV files with the following minimum required columns:

| File             | Required Columns                  | Description                          |
| ---------------- | --------------------------------- | ------------------------------------ |
| patients.csv     | Id, BIRTHDATE                     | Patient identifiers and birth dates  |
| conditions.csv   | START, PATIENT, CODE              | Diagnoses and condition records      |
| medications.csv  | START, PATIENT, CODE, DESCRIPTION | Medication records                   |
| observations.csv | DATE, PATIENT, CODE, VALUE        | Laboratory and clinical observations |

Additional fields, such as gender, death date, medication stop date, observation units, and descriptions, are used where available.

The application is designed around the Coherent Data Set format. The dataset itself is not included in this repository.

**Dataset attribution:** Coherent Data Set, MITRE, licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).

---

## API Reference

The application exposes lightweight HTTP endpoints for dataset management and cohort analysis.

| Endpoint        | Method | Description                                                              |
| --------------- | ------ | ------------------------------------------------------------------------ |
| `/`             | GET    | Serves the web interface                                                 |
| `/api/meta`     | GET    | Returns available filters, processing report, and research configuration |
| `/api/status`   | GET    | Returns dataset processing status                                        |
| `/api/upload`   | POST   | Accepts a clinical dataset ZIP                                           |
| `/api/count`    | POST   | Executes a cohort count query                                            |
| `/api/selftest` | POST   | Runs built-in validation and security checks                             |

### Example Cohort Query

`POST /api/count`

```json
{
  "filters": [
    {
      "kind": "diagnosis",
      "code": "44054006"
    },
    {
      "kind": "drug",
      "name": "metformin",
      "min_age": 18
    },
    {
      "kind": "lab",
      "code": "4548-4",
      "op": ">",
      "value": 5.7,
      "after_drug": "metformin"
    }
  ]
}
```

The filters are combined using AND logic. A successful response contains an aggregate patient count, provided the result satisfies the privacy restrictions.

---

## Deployment

### Render

Render is the recommended deployment platform because it supports the application's dataset upload workflow.

1. Push the repository to GitHub.
2. Sign in to [Render](https://render.com/).
3. Select **New → Blueprint**.
4. Connect your GitHub repository.
5. Allow Render to detect the existing `render.yaml`.
6. Apply the configuration and wait for deployment.

The existing configuration starts the application using:

```bash
python run.py --demo --host 0.0.0.0
```

### Vercel

The repository also includes a Vercel configuration for deploying the sample-cohort version.

Dataset uploads are disabled on Vercel because of serverless request-size limitations.

---

## Privacy and Security Considerations

Privacy is incorporated into the data-processing and querying workflow.

- Direct identifiers are replaced with keyed pseudonymous tokens.
- Dates are shifted consistently to reduce exposure of original timelines.
- The pipeline checks for identifier leakage before accepting a completed database.
- User-defined queries are restricted to supported filter types.
- SQL parameters are used instead of directly executing user-provided SQL.
- Queries that could expose fewer than 10 individuals are refused.
- Differencing protection restricts potentially revealing comparisons between overlapping queries.
- Uploaded raw files are deleted after processing.
- Dataset sessions expire after 30 minutes.

**Important:** Pseudonymization is not equivalent to anonymization. The application currently has no user authentication and is intended for synthetic datasets and controlled demonstrations. It is not a certified clinical system or a production environment for identifiable patient information.

---

## Current Limitations

- Only the supported four-file CSV dataset structure is accepted.
- The query interface supports a defined set of clinical filters rather than arbitrary SQL.
- Minimum cohort-size restrictions may prevent some small-group analyses.
- Uploaded datasets and generated results are temporary.
- The application does not currently provide user authentication or persistent multi-user storage.
- Clinical normalization is rule-based and limited to the implemented measurement and medication mappings.

---

## Future Scope

Potential areas for further development include:

- Support for additional clinical dataset formats and healthcare interoperability standards.
- Expanded clinical terminology and medication normalization.
- More flexible cohort definitions and temporal analysis.
- Persistent and access-controlled dataset storage.
- Role-based access and user authentication.
- More detailed data-quality analytics and visual reporting.
- Improved scalability for larger clinical datasets.

---

## License

Dataset attribution: Coherent Data Set by MITRE, licensed under CC BY 4.0. The dataset is not bundled with this repository.

---

**Cohort Desk** — Making clinical datasets easier to process, explore, and analyze while keeping privacy considerations at the centre of the workflow.
