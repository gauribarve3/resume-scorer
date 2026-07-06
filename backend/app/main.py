import os
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
# pyrefly: ignore [missing-import]
from fastapi.staticfiles import StaticFiles
from backend.app.core.schemas import ResumeData, JobDescription, ScoreBreakdown
from backend.app.services.parser import ResumeParser
from backend.app.services.scorers import calculate_comprehensive_score
from backend.app.services.auditor import RobustnessAuditor

app = FastAPI(
    title="ResumeXray API",
    description="Resume Robustness Auditor Backend (Phase 0 Parser & Phase 1 Baseline Scorers)",
    version="0.1.0"
)

# Resolve static directory relative to main.py location
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(static_dir, exist_ok=True)

# Mount static files under /static
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def serve_root():
    """Serves the static index.html frontend page."""
    index_path = os.path.join(static_dir, "index.html")
    if not os.path.exists(index_path):
        return {"message": "Welcome to ResumeXray backend. Frontend static files not found."}
    return FileResponse(index_path)

@app.get("/features")
async def serve_features():
    """Serves the features subpage."""
    return FileResponse(os.path.join(static_dir, "features.html"))

@app.get("/engine")
async def serve_engine():
    """Serves the about engine subpage."""
    return FileResponse(os.path.join(static_dir, "engine.html"))

@app.get("/faqs")
async def serve_faqs():
    """Serves the FAQs subpage."""
    return FileResponse(os.path.join(static_dir, "faqs.html"))

@app.get("/signin")
async def serve_signin():
    """Serves the signin/signup page."""
    return FileResponse(os.path.join(static_dir, "signin.html"))

@app.get("/health")
def health_check():
    """Simple API status check."""
    return {"status": "healthy", "service": "ResumeXray"}

@app.post("/parse", response_model=ResumeData)
async def parse_resume(file: UploadFile = File(...)):
    """Uploads a PDF or DOCX resume and extracts structured sections."""
    file_bytes = await file.read()
    if not file.filename:
        raise HTTPException(status_code=400, detail="Invalid file uploaded (no filename)")
        
    try:
        parsed_resume = ResumeParser.parse_resume(file_bytes, file.filename)
        return parsed_resume
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Parsing failed: {str(e)}")

@app.post("/score", response_model=ScoreBreakdown)
async def score_resume(
    file: UploadFile = File(...),
    jd_text: str = Form(...)
):
    """Parses an uploaded resume and scores it against a provided job description."""
    file_bytes = await file.read()
    if not file.filename:
        raise HTTPException(status_code=400, detail="Invalid file uploaded (no filename)")

    try:
        # Parse the resume
        resume_data = ResumeParser.parse_resume(file_bytes, file.filename)
        
        # Parse the job description
        jd_data = ResumeParser.parse_job_description(jd_text)
        
        # Calculate scores
        scores = calculate_comprehensive_score(resume_data, jd_data)
        return scores
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scoring failed: {str(e)}")

@app.post("/audit")
async def audit_resume(
    file: UploadFile = File(...),
    jd_text: str = Form(...)
):
    """Audits the robustness of the resume scorer against meaning-preserving modifications."""
    file_bytes = await file.read()
    if not file.filename:
        raise HTTPException(status_code=400, detail="Invalid file uploaded (no filename)")

    try:
        resume_data = ResumeParser.parse_resume(file_bytes, file.filename)
        jd_data = ResumeParser.parse_job_description(jd_text)
        
        auditor = RobustnessAuditor()
        report = auditor.audit(resume_data, jd_data)
        return report
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Audit failed: {str(e)}")
