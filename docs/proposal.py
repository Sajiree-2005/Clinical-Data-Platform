from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph
s = getSampleStyleSheet(); body = s["BodyText"]; body.fontSize = 9.2; body.leading = 12
sections = {
"Design": ["Four CSVs stream into one SQLite store using only the Python standard library, so one command runs anywhere. Columns are allow-listed: anything not needed is never stored.",
 "Identifiers become keyed HMAC-SHA256 tokens. Birth dates are not stored; age at first drug date is computed before dates are shifted by one secret offset per patient. A leak scan aborts the build if a raw identifier survives.",
 "Result on the supplied data: <b>66 patients</b>, identical with and without date shifting, and matched by verify.py, which reads the raw files and shares no code with the pipeline."],
"Data decisions": ["1,249 exact duplicate observations removed and logged. Blank STOP means ongoing. 70 medication stops earlier than their start are blanked, not dropped, so a first-prescription date cannot move.",
 "12,773 globulin rows say g/L but hold g/dL values: relabelled, not converted. eGFR mL/min is assumed to mean per 1.73 m2. Records dated after death are kept and counted. HbA1c in mmol/mol is converted; other units are rejected."],
"Several queries that reveal one person": ["Built: no user SQL; counts under 10 and complements of 1 to 9 are refused; a cohort nested with an earlier answer and differing by fewer than 10 is refused. All refusals read the same. The idea comes from tracker (differencing) attacks in statistical disclosure control.",
 "In production I would add: per-researcher login and a persistent audit log, query budgets and rate limits, checks across non-nested combinations of answers, and differential privacy noise where exact counts are not required."],
"Limits and what was left out": ["The overlap guard catches only nested pairs, lives in memory, and is shared by all users, so one person's queries can block another's. A refusal itself carries some information. No authentication. The hosted demo uses invented patients. Different date offsets protect dates but intervals between a patient's events remain."],
"AI log": ["Used Claude to profile the data, write the code, interface, tests and this page.",
 "What it got wrong: its first version dropped the 70 stop-before-start prescriptions, which could change a first metformin date on another folder; changed to keep them. Its first test run failed because the tests folder was not a package; fixed."]}
story = [Paragraph("Cohort desk: a mini clinical data platform", s["Title"])]
for title, paragraphs in sections.items():
    story.append(Paragraph(title, s["Heading3"])); story += [Paragraph(p, body) for p in paragraphs]
SimpleDocTemplate("docs/proposal.pdf", leftMargin=54, rightMargin=54, topMargin=36, bottomMargin=36).build(story)
