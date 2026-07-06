# 🛡️ ResumeXray

### *An open-source ATS robustness auditor and hybrid semantic resume matching engine running 100% offline.*

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0%2B-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-1.2%2B-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org)
[![Build Status](https://img.shields.io/badge/CI-passing-success?logo=github-actions&logoColor=white)](https://github.com)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## 📖 Overview

Standard Applicant Tracking Systems (ATS) score candidate profiles using either rigid keyword frequency counts or opaque vector embeddings. However, these systems are notoriously fragile. A candidate can easily "game" the system by stuffing hidden keywords, while minor formatting anomalies, alternate synonyms, or bullet-point rearrangements can drastically swing scores and filter out qualified candidates.

**ResumeXray** changes this by introducing an **ATS Robustness Auditor**. Beyond merely scoring a resume against a Job Description (JD), ResumeXray automatically runs a series of meaning-preserving, structural, and lexical simulations (perturbations) on the candidate's CV. By measuring how much these modifications swing the final score, ResumeXray calculates a **Robustness Index**—giving hiring managers and candidates a transparent health-check on how reliably their resume will perform in standard screening systems.

---

## ✨ Key Features

*   **📂 Multi-Format Document Parser**: Extracts structured resume text from **PDF**, **DOCX**, and **Images/Screenshots** using local offline optical character recognition (OCR) powered by `EasyOCR`.
*   **🎯 Hybrid Match Scoring**: Computes two independent matching indices:
    *   **TF-IDF Overlap**: Keyword frequency matching using Scikit-Learn.
    *   **Semantic Similarity**: Dense-vector mapping using a local `all-MiniLM-L6-v2` Sentence Transformer running entirely on CPU.
*   **🛡️ Robustness Auditing Pipeline**: Subject resumes to 5 distinct robustness tests:
    *   **Bullet Reordering**: Rearranges work experience items to audit position-bias.
    *   **Synonym Substitution**: Swaps verbs/adjectives with professional synonyms (offline lookup or optional Gemini LLM).
    *   **Layout Simulation**: Simulates column-extraction warnings (vertical vs. horizontal reading anomalies).
    *   **Keyword Stuffing Detection**: Audits scoring vulnerability to dense, out-of-context lists of target keywords.
    *   **Verbosity & Length Bias**: Compresses or expands descriptions to check for length-bias in the embeddings.
*   **📊 Premium Interactive Analytics Dashboard**: A single-page application (SPA) displaying matching metrics, key tech-stack gaps, critical semantic recommendations, and plain-language diagnostic reports.
*   **📄 Print & PDF Export**: One-click print stylesheet formatting to export the evaluation report as a clean PDF document.

---

## ⚙️ Architecture & Workflow

ResumeXray is structured as an offline-first hybrid scoring and auditing environment:

```mermaid
graph TD
    A[Upload Resume: PDF / DOCX / Image] --> B{File Extension?}
    B -->|PDF / DOCX| C[Extract text via PyMuPDF / docx]
    B -->|PNG / JPG / JPEG| D[Extract text via EasyOCR CPU]
    C --> E[ResumeParser Segment Sections & Name]
    D --> E
    E --> F[Hybrid Scoring Engine]
    G[Target Job Description] --> F
    F --> H[Compute Baseline Scores: TF-IDF & Embeddings]
    H --> I[Robustness Auditor]
    I --> J[Run 5 Perturbation Pipelines]
    J --> K[Re-Score and Measure Score Swing]
    K --> L[Generate Robustness Index & Plain-text Diagnostics]
    L --> M[Render SPA Dashboard & Report PDF Export]
```

---

## 🛠️ Tech Stack

*   **Frontend**: HTML5, Vanilla CSS3 (custom dark/light tokens and print styles), ES6+ Javascript (SPA architecture).
*   **Backend**: FastAPI, Uvicorn, Pydantic (data validation schemas).
*   **Document Parsing & OCR**: PyMuPDF, pdfplumber, python-docx, Pillow, EasyOCR.
*   **AI/ML Core**: PyTorch (CPU-mode), Scikit-Learn (TF-IDF Vectorizer), Sentence-Transformers (`all-MiniLM-L6-v2`).
*   **Testing & CI**: pytest, pytest-cov, GitHub Actions.

---

## 📂 Project Structure

```
resume-scorer/
├── .github/
│   └── workflows/
│       └── ci.yml             # GitHub Actions CI running pytest on push
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   └── schemas.py     # Pydantic schemas (ResumeData, ScoreBreakdown, etc.)
│   │   ├── services/
│   │   │   ├── perturbations/  # Perturbation classes (Base, Layout, Reordering, Stuffing, Synonyms, Verbosity)
│   │   │   │   ├── __init__.py
│   │   │   │   ├── base.py
│   │   │   │   ├── layout.py
│   │   │   │   ├── reordering.py
│   │   │   │   ├── stuffing.py
│   │   │   │   ├── synonyms.py
│   │   │   │   └── verbosity.py
│   │   │   ├── auditor.py     # RobustnessAuditor and diagnostics generator
│   │   │   ├── parser.py      # ResumeParser (PDF/DOCX/OCR)
│   │   │   └── scorers.py     # TF-IDF & Sentence Transformer similarity calculations
│   │   ├── static/            # Frontend SPA
│   │   │   ├── app.js         # AJAX request handling and interactive UI drawing
│   │   │   ├── style.css      # Curated dark/light and print CSS stylesheets
│   │   │   ├── index.html     # Landing page and workspace
│   │   │   ├── signin.html    # Standalone sign-in and signup portal
│   │   │   ├── features.html  # Diagnostic explanation hub
│   │   │   ├── engine.html    # Scoring engine documentation hub
│   │   │   └── faqs.html      # Practical FAQs and tips
│   │   └── main.py            # FastAPI router serving endpoints and static files
│   ├── tests/                 # Pytest test suite
│   ├── create_sample_files.py # Utility script to generate sample resume/JDs
│   └── requirements.txt       # Consolidated Python dependencies
├── data/
│   └── samples/               # Sample documents generated for testing
├── .gitignore
├── LICENSE
└── README.md
```

---

## 🚀 Installation & Setup

ResumeXray is designed to run entirely locally.

### 1. Prerequisite: Python
Ensure you have Python 3.10 or higher installed.

### 2. Clone the Repository
```bash
git clone https://github.com/gauribarve3/resume-scorer.git
cd resume-scorer
```

### 3. Create and Activate a Virtual Environment
*   **Windows**:
    ```powershell
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    ```
*   **Mac/Linux**:
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    ```

### 4. Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### 5. Generate Sample Resumes and Job Descriptions
Generate test templates under the `data/samples/` folder:
```bash
python backend/create_sample_files.py
```

### 6. Run the Application
Start the FastAPI server:
```bash
python -m uvicorn backend.app.main:app --reload
```
Open your browser and navigate to **`http://127.0.0.1:8000/`**.

---

## 🔒 Environment Variables

By default, ResumeXray runs **100% offline** using local rule-based lookups for synonym swaps and structural modifications. 

However, if you want to use the LLM-based synonym paraphrasing and verbosity modification variants, copy your Gemini API Key into your environment:

```ini
# .env file or shell environment
GEMINI_API_KEY=your_google_gemini_api_key_here
```

---

## 🖥️ Usage & Demo

1.  **Upload CV**: Drag and drop or browse to select a resume in **PDF**, **DOCX**, or image screenshot format (`.png`, `.jpg`, `.jpeg`).
2.  **Select Job Description**: Choose a preset job template (Python/FastAPI Developer, React Developer, or Equity Research Analyst) or select the **Custom** option and paste requirements in the textarea.
3.  **Run Baseline Match**: Calculates standard keyword scores and embedding match percentages.
4.  **Run Robustness Audit**: Simulates all 5 perturbation algorithms, compiles average swings, computes the final Robustness Index, extracts missing skills, and renders plain-language recommendations.
5.  **Export**: Click **Export Report (PDF)** to print or save the document as a structured PDF.

---

## 🔌 API Endpoints

FastAPI endpoints are fully documented at `http://127.0.0.1:8000/docs` (Swagger) and `http://127.0.0.1:8000/redoc`.

| Method | Endpoint | Description | Request Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| **GET** | `/` | Serves the main SPA Auditor dashboard. | — | `FileResponse` (HTML) |
| **GET** | `/signin` | Serves the standalone Sign In page. | — | `FileResponse` (HTML) |
| **GET** | `/features` | Serves the audit subpage detailing perturbations. | — | `FileResponse` (HTML) |
| **POST** | `/parse` | Extracts structured sections and candidate name. | `file: UploadFile` | `ResumeData` (JSON) |
| **POST** | `/score` | Calculates baseline TF-IDF and embedding similarity. | `file: UploadFile`, `jd_text: Form` | `ScoreBreakdown` (JSON) |
| **POST** | `/audit` | Conducts a robustness audit and sensitivity analysis. | `file: UploadFile`, `jd_text: Form` | `AuditReport` (JSON) |

---

## 🧠 Challenges & Engineering Decisions

*   **Offline-First ML Inference**: Using a local `all-MiniLM-L6-v2` transformer ensures that the candidate profiles are processed entirely locally. To optimize performance, the sentence transformer model is loaded once and cached in memory using a singleton pattern.
*   **OCR Integration Overhead**: Supporting image uploads (e.g. screenshots) without requiring bulky C++ installations (like Tesseract binaries on Windows) was achieved by introducing `EasyOCR`. A cached, class-level single-threaded CPU reader prevents unnecessary GPU initialization overhead.
*   **Sensitivity Index Design**: The Robustness Index is calculated by measuring the average deviation (Max Swing) of score fluctuations across all successful simulations. This mathematical approach penalizes models that are highly vulnerable to surface modifications:
    $$\text{Robustness Index} = \max(0, 1 - \text{Average}(\text{Max\_Swing}_i)) \times 100$$

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:
1.  Fork the repository.
2.  Create your feature branch (`git checkout -b feature/AmazingFeature`).
3.  Ensure the test suite passes:
    ```bash
    $env:PYTHONPATH="."; .venv\Scripts\pytest
    ```
4.  Commit your changes (`git commit -m 'Add some AmazingFeature'`).
5.  Push to the branch (`git push origin feature/AmazingFeature`).
6.  Open a Pull Request.

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
