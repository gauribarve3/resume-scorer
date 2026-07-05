# ResumeXray — Resume Scorer Robustness Auditor

ResumeXray is a portfolio project designed to audit the robustness of ATS (Applicant Tracking System) scorers. Rather than providing a single opaque score, ResumeXray tests how stable your score is under surface-level, meaning-preserving changes.

This repository contains the first two stages of the project:
*   **Stage 1: Parser (Phase 0)**: Extracts structured sections and bullet points from PDF/DOCX resumes and parses job description text.
*   **Stage 2: Baseline Scorers (Phase 1)**: Computes keyword overlap using **TF-IDF** (with Scikit-Learn) and semantic similarity using **Sentence-Transformers** (with a local `all-MiniLM-L6-v2` model running entirely on CPU, no paid API keys required).

---

## Folder Structure

```
resume-scorer/
├── .github/
│   └── workflows/
│       └── ci.yml             # GitHub Actions CI running tests on push
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI entrypoint exposing parsing & scoring endpoints
│   │   ├── core/
│   │   │   └── schemas.py     # Pydantic schemas (ResumeData, JobDescription, etc.)
│   │   └── services/
│   │       ├── parser.py      # stage 1 parsing logic (pdfplumber / python-docx)
│   │       └── scorers.py     # stage 2 scoring logic (TF-IDF / sentence-embeddings)
│   ├── tests/
│   │   ├── test_parser.py     # Unit tests for parsing and section parsing
│   │   └── test_scorers.py    # Unit tests for TF-IDF and embedding similarity
│   ├── requirements.txt       # Backend dependencies
│   └── create_sample_files.py # Script to generate sample docx/txt files
├── frontend/
│   ├── app.py                 # Streamlit UI dashboard
│   └── requirements.txt       # Streamlit dependencies
├── data/
│   └── samples/               # Generated test resumes/JDs (run create_sample_files.py)
└── README.md
```

---

## Installation & Setup

1.  **Create a Virtual Environment**:
    ```bash
    python -m venv .venv
    ```

2.  **Activate Virtual Environment**:
    *   **Windows (PowerShell)**:
        ```powershell
        .\.venv\Scripts\Activate.ps1
        ```
    *   **Mac/Linux**:
        ```bash
        source .venv/bin/activate
        ```

3.  **Install Dependencies**:
    ```bash
    pip install -r backend/requirements.txt
    pip install -r frontend/requirements.txt
    ```

4.  **Generate Sample Files**:
    ```bash
    python backend/create_sample_files.py
    ```

---

## Running the Application

### 1. Run the Streamlit Interface
The Streamlit app runs the parser and scoring engine directly in a simple, responsive dashboard:
```bash
streamlit run frontend/app.py
```

### 2. Run the FastAPI Backend (Optional)
If you want to run the core parsing and scoring logic as an API:
```bash
uvicorn backend.app.main:app --reload
```
You can access the interactive API docs at `http://127.0.0.1:8000/docs`.

---

## Running the Test Suite

We use `pytest` to run tests with coverage reporting.

```bash
pytest backend/tests/ --cov=backend/app
```
