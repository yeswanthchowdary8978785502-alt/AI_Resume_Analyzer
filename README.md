# Advanced Resume Analyzer

A local Python and Streamlit capstone project that compares resume text with a job description. It combines explainable skill detection with word and character TF-IDF similarity, shows the text evidence behind recognized skills, and lets the user adjust how much each score component contributes.

## Features

- PDF and DOCX upload with in-memory text extraction (up to 10 MB).
- Extracted resume text preview.
- A categorized skill taxonomy with editable aliases in `skill_matcher.py`.
- Per-skill evidence snippets from both the job description and resume.
- Requirement-aware skill weights: required (3), standard (2), and preferred (1), based on wording in the same line or sentence.
- Word and two-word-phrase TF-IDF cosine similarity.
- Character n-gram TF-IDF similarity to catch small spelling or formatting differences.
- Adjustable score fusion, category coverage summaries, and a sortable evidence table.
- Local-only analysis; no cloud model, API call, or resume upload to an external service.

## Learning topics

This project demonstrates text preprocessing, regex-based entity extraction, feature engineering, sparse vectorization, cosine similarity, heuristic feature weighting, score fusion, explainability, and a Streamlit dashboard. The text similarity uses scikit-learn TF-IDF; it is not a transformer or a contextual language model.

## Requirements

- Python 3.10 or newer
- Internet access during package installation
- A text-based PDF or DOCX (scanned PDF images need an OCR extension)

## Setup and run on Windows

Open PowerShell in this project folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address Streamlit prints, usually `http://localhost:8501`.

If PowerShell blocks environment activation, call the virtual environment's Python directly:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Setup and run on macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## How the scores work

### Weighted skill coverage

For each skill recognized in the job description, the app checks for its name or a listed alias in the resume. It gives the skill a weight based on requirement language found in the same line or sentence:

- Required or essential: weight 3
- No priority cue: weight 2
- Preferred, a bonus, or nice to have: weight 1

Weighted coverage is the sum of weights for skills found in the resume divided by the sum for all recognized job-description skills.

### Text overlap

Two local TF-IDF cosine similarities are combined:

- Word and two-word-phrase overlap: 75%
- Character n-gram overlap: 25%

The character features can handle some small spelling or formatting changes. Both scores measure overlap in text features; they do not understand meaning or verify someone's ability.

### Hybrid reference score

The sidebar slider chooses the share assigned to weighted skill coverage. The rest comes from combined text overlap:

```text
hybrid score = skill share × weighted skill coverage
             + (1 − skill share) × combined text overlap
```

The default is 75% skill coverage and 25% text overlap. If no built-in skills are detected in the job description, the app shows text-overlap diagnostics but does not create a hybrid score.

## Customize the taxonomy

Edit `SKILL_ALIASES` and `SKILL_CATEGORIES` in `skill_matcher.py`. Keep aliases specific to avoid accidental matches. The same file contains the requirement-cue rules and weights. The category summary is descriptive; it is not a score adjustment.

## Project structure

- `app.py` — Streamlit interface, input handling, and report display
- `analysis_engine.py` — TF-IDF similarities, score fusion, and category summaries
- `skill_matcher.py` — skills, aliases, requirement weights, and evidence snippets
- `resume_parser.py` — in-memory PDF/DOCX text extraction
- `requirements.txt` — Python dependencies
- `.streamlit/config.toml` — binds the server to `127.0.0.1`, sets a 10 MB upload limit, and disables usage statistics

## Privacy and limitations

The app is configured to bind to `127.0.0.1` and processes uploaded files and pasted job descriptions in the local Streamlit session. It does not save resume content or send it to an external service. Package installation downloads software libraries, but resume text is not part of that download. Remove the upload in the file picker to clear it from the current session.

Use this app locally, not as a public or shared deployment for personal documents. It reads selectable text only; there is no OCR. Skill matching is limited to the built-in taxonomy and aliases. Requirement weights depend on simple wording cues, while TF-IDF misses synonyms and deeper context. A high or low score is not a measure of job fit, employability, or a hiring decision.
