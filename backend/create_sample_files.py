import os
import docx

def create_sample_docx():
    os.makedirs("data/samples", exist_ok=True)
    doc_path = "data/samples/resume_software_engineer.docx"
    
    doc = docx.Document()
    doc.add_heading("Jane Doe", level=0)
    
    doc.add_paragraph("Email: jane.doe@example.com | Phone: 123-456-7890 | GitHub: github.com/janedoe")
    
    doc.add_heading("Summary", level=1)
    doc.add_paragraph(
        "Detail-oriented Software Engineer with 3+ years of experience building web applications using Python, "
        "FastAPI, and SQL databases. Passionate about testing, robustness, and semantic search systems."
    )
    
    doc.add_heading("Experience", level=1)
    doc.add_paragraph("• Developed and deployed robust microservices using Python and FastAPI, increasing throughput by 40%.", style="List Bullet")
    doc.add_paragraph("• Designed database schemas and optimized complex SQL queries in PostgreSQL, reducing query latency by 50ms.", style="List Bullet")
    doc.add_paragraph("• Led a team of 3 engineers to deliver an internal search engine utilizing sentence-transformers embeddings.", style="List Bullet")
    
    doc.add_heading("Education", level=1)
    doc.add_paragraph("• Bachelor of Science in Computer Science, State University (2018 - 2022)", style="List Bullet")
    
    doc.add_heading("Skills", level=1)
    doc.add_paragraph("Programming Languages: Python, JavaScript, SQL, Bash")
    doc.add_paragraph("Frameworks & Tools: FastAPI, Flask, Scikit-learn, Git, Docker, Pytest")
    doc.add_paragraph("Databases: PostgreSQL, SQLite, Redis")
    
    doc.add_heading("Projects", level=1)
    doc.add_paragraph("ResumeXray - ATS Robustness Auditor", style="Subtitle")
    doc.add_paragraph("Built a local auditor tool using sentence-transformers to test ATS scoring robustness against meaning-preserving bullet point edits.")
    
    doc.save(doc_path)
    print(f"Sample DOCX resume created at: {doc_path}")

def create_sample_jd():
    jd_path = "data/samples/job_description_engineer.txt"
    jd_text = """Software Engineer (Python/FastAPI)

Role Overview:
We are looking for a Software Engineer to join our core backend engineering team. You will build high-performance microservices, design robust APIs, and work closely with our data engineering and ML teams.

Requirements:
- 3+ years of professional software development experience.
- Strong proficiency in Python and FastAPI backend development.
- Solid experience writing optimized SQL queries and working with relational databases like PostgreSQL.
- Experience writing clean, maintainable code with unit tests (pytest).
- Experience or interest in sentence embeddings and machine learning is a plus.
"""
    with open(jd_path, "w", encoding="utf-8") as f:
        f.write(jd_text)
    print(f"Sample Job Description created at: {jd_path}")

if __name__ == "__main__":
    create_sample_docx()
    create_sample_jd()
