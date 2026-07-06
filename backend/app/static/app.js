// DOM Elements
const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('file-upload');
const fileLabel = document.getElementById('file-label');
const jdInput = document.getElementById('jd-input');
const btnAudit = document.getElementById('btn-audit');
const btnBaseline = document.getElementById('btn-baseline');

const placeholderCard = document.getElementById('placeholder-card');
const auditWorkspace = document.getElementById('audit-workspace');

const cvInitials = document.getElementById('cv-initials');
const cvName = document.getElementById('cv-name');
const cvSummary = document.getElementById('cv-summary');
const cvExperienceBullets = document.getElementById('cv-experience-bullets');

const scoreCircle = document.getElementById('score-circle');
const scoreValue = document.getElementById('score-value');
const baselineTfidf = document.getElementById('baseline-tfidf');
const baselineEmbed = document.getElementById('baseline-embed');
const chatStream = document.getElementById('chat-stream');

const actionItemsCard = document.getElementById('action-items-card');
const missingKeywordsList = document.getElementById('missing-keywords-list');
const semanticGapsList = document.getElementById('semantic-gaps-list');

// SVG Circle circumference initialization
const radius = scoreCircle.r.baseVal.value;
const circumference = radius * 2 * Math.PI;
scoreCircle.style.strokeDasharray = `${circumference} ${circumference}`;
scoreCircle.style.strokeDashoffset = circumference;

function setProgress(percent) {
    const offset = circumference - (percent / 100) * circumference;
    scoreCircle.style.strokeDashoffset = offset;
    scoreValue.textContent = `${Math.round(percent)}%`;
}

// Drag & Drop handlers
dropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.classList.remove('dragover');
    
    if (e.dataTransfer.files.length > 0) {
        const file = e.dataTransfer.files[0];
        const ext = file.name.split('.').pop().toLowerCase();
        if (['pdf', 'docx', 'doc', 'png', 'jpg', 'jpeg'].includes(ext)) {
            fileInput.files = e.dataTransfer.files;
            handleFileSelection(file);
        } else {
            alert('Unsupported file format. Please upload a PDF, DOCX, or Image (PNG/JPG/JPEG).');
        }
    }
});

fileInput.addEventListener('change', () => {
    if (fileInput.files.length > 0) {
        const file = fileInput.files[0];
        handleFileSelection(file);
    }
});

function handleFileSelection(file) {
    const ext = file.name.split('.').pop().toLowerCase();
    if (!['pdf', 'docx', 'doc', 'png', 'jpg', 'jpeg'].includes(ext)) {
        alert('Unsupported file format. Please upload a PDF, DOCX, or Image (PNG/JPG/JPEG).');
        fileInput.value = '';
        fileLabel.textContent = 'No file selected';
        return;
    }
    fileLabel.textContent = `Selected: ${file.name}`;

    // Auto scroll down to settings/job description part
    const workspaceSettings = document.getElementById('workspace-settings');
    if (workspaceSettings) {
        setTimeout(() => {
            workspaceSettings.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 150);
    }
}

// Job Description Presets
const jdPresets = document.getElementById('jd-presets');
const presetTexts = {
    fastapi: `Software Engineer (Python/FastAPI)

Role Overview:
We are looking for a Software Engineer to join our core backend engineering team. You will build high-performance microservices, design robust APIs, and work closely with our data engineering and ML teams.

Requirements:
- 3+ years of professional software development experience.
- Strong proficiency in Python and FastAPI backend development.
- Solid experience writing optimized SQL queries and working with relational databases like PostgreSQL.
- Experience writing clean, maintainable code with unit tests (pytest).
- Experience or interest in sentence embeddings and machine learning is a plus.`,

    frontend: `Frontend React Developer

Role Overview:
We are seeking a talented Frontend Developer to build clean, responsive, and interactive user interfaces for our SaaS platform.

Requirements:
- 2+ years of professional React.js development experience.
- Strong understanding of JavaScript/ES6+, HTML5, and CSS3.
- Experience with state management (Redux/Zustand) and TailwindCSS.
- Experience writing front-end unit tests (Jest, React Testing Library).
- Familiarity with modern build tools like Vite, Webpack, or Next.js.`,

    equity: `Equity Research Analyst

Role Overview:
We are seeking an experienced equity research analyst to join our team at [Company X].

As an equity research analyst, your role is pivotal in providing insightful and actionable investment research to our firm. You will conduct thorough research, analyse financial data and provide actionable investment recommendations. The ideal candidate is a detail-oriented professional with strong analytical skills, a passion for economics, and a keen understanding of financial market dynamics in India.

Required skills and qualifications
- Bachelor’s degree in Finance, Economics, Accounting or a related field.
- Demonstrable experience as an Equity Research Analyst, Financial Analyst or similar role with a minimum of 3 years in equity research or investment analysis.
- Strong understanding of financial markets, investment strategies and valuation methodologies in the Indian context.
- Excellent analytical and quantitative skills, with the ability to interpret complex data.
- Proficiency in financial modelling, valuation techniques and equity research tools (e.g., Bloomberg, FactSet).
- Advanced knowledge of MS Excel and other commonly used financial software.
- Strong written and verbal communication skills, with the ability to present complex information clearly and concisely.`
};

jdPresets.addEventListener('change', (e) => {
    const selected = e.target.value;
    if (selected === 'custom') {
        jdInput.value = '';
        jdInput.placeholder = "Paste your custom job description requirements, tech stack, or responsibilities here...";
        jdInput.focus();
    } else if (presetTexts[selected]) {
        jdInput.value = presetTexts[selected];
    }
});

// Export PDF / Print Handler
const btnExport = document.getElementById('btn-export');
btnExport.addEventListener('click', () => {
    window.print();
});

// Event Listeners for actions
btnBaseline.addEventListener('click', () => runAction('baseline'));
btnAudit.addEventListener('click', () => runAction('audit'));

async function runAction(actionType) {
    const file = fileInput.files[0];
    const jdText = jdInput.value.trim();

    if (!file) {
        alert('Please upload a resume file first.');
        return;
    }
    if (!jdText) {
        alert('Please paste the job description.');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('jd_text', jdText);

    btnBaseline.disabled = true;
    btnAudit.disabled = true;
    
    if (actionType === 'baseline') {
        btnBaseline.textContent = '⏳ Analyzing...';
    } else {
        btnAudit.textContent = '⏳ Auditing...';
    }

    try {
        if (actionType === 'baseline') {
            const response = await fetch('/score', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Failed to score');
            }

            const data = await response.json();
            renderBaseline(data, file.name);
        } else {
            const response = await fetch('/audit', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Failed to audit');
            }

            const data = await response.json();
            renderAudit(data, file.name);
        }

        // Switch workspace views
        placeholderCard.style.display = 'none';
        auditWorkspace.style.display = 'block';

        // Smooth scroll down to the results
        setTimeout(() => {
            auditWorkspace.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 100);

    } catch (e) {
        alert(`Error: ${e.message}`);
    } finally {
        btnBaseline.disabled = false;
        btnAudit.disabled = false;
        btnBaseline.textContent = '📊 Run Baseline Match';
        btnAudit.textContent = '🔒 Run Robustness Audit';
    }
}

function renderBaseline(data, filename) {
    // 1. Render score circle (uses embedding score)
    const semScore = data.embedding_score * 100;
    setProgress(semScore);
    
    // 2. Render details
    baselineTfidf.textContent = `${Math.round(data.tfidf_score * 100)}%`;
    baselineEmbed.textContent = `${Math.round(semScore)}%`;

    // 3. Render CV Section Content Preview
    renderCVPreview(data.details, filename);

    // 4. Render Action Items
    renderActionItems(data.details);

    // 5. Render default notice in chat stream
    chatStream.innerHTML = `
        <div class="chat-bubble pass">
            <div class="chat-icon">✅</div>
            <div class="chat-content">
                <h5>Baseline Match Success</h5>
                <p>Calculated keyword match and concept similarity scores. Click on 'Run Robustness Audit' to test how easily these scores shift.</p>
            </div>
        </div>
    `;
}

function renderAudit(data, filename) {
    const baseline = data.baseline;
    const sensAnalysis = data.sensitivity_analysis;
    const diagnostics = data.diagnostics;

    // 1. Calculate overall Robustness Index (average of 1 - swing)
    let swings = [];
    for (const key in sensAnalysis) {
        if (sensAnalysis[key].status === 'completed') {
            swings.push(sensAnalysis[key].embedding.max_swing);
        }
    }
    const avgSwing = swings.length > 0 ? (swings.reduce((a, b) => a + b, 0) / swings.length) : 0;
    const robustnessIdx = Math.max(0, 1 - avgSwing) * 100;

    // Set gauge values
    setProgress(robustnessIdx);
    baselineTfidf.textContent = `${Math.round(baseline.tfidf_score * 100)}%`;
    baselineEmbed.textContent = `${Math.round(baseline.embedding_score * 100)}%`;

    // 2. Render CV Section Content Preview
    renderCVPreview(baseline.details, filename);

    // 3. Render Action Items
    renderActionItems(baseline.details);

    // 4. Render Diagnostics Chat Bubbles
    chatStream.innerHTML = '';
    diagnostics.forEach(diag => {
        const bubble = document.createElement('div');
        const severity = diag.severity.toLowerCase(); // 'pass', 'warning', 'critical'
        
        let emoji = '✅';
        if (severity === 'warning') emoji = '⚠️';
        if (severity === 'critical') emoji = '🚨';
        
        bubble.className = `chat-bubble ${severity}`;
        bubble.innerHTML = `
            <div class="chat-icon">${emoji}</div>
            <div class="chat-content">
                <h5>${diag.category}</h5>
                <p>${diag.message}</p>
            </div>
        `;
        chatStream.appendChild(bubble);
    });
}

function renderCVPreview(details, filename) {
    if (!details || !details.resume_sections) {
        cvName.textContent = filename.split('.')[0].replace(/_/g, ' ').replace(/-/g, ' ');
        cvInitials.textContent = cvName.textContent.charAt(0).toUpperCase();
        cvSummary.textContent = "Structured CV audit completed. Showing sensitivity analysis breakdown under meaning-preserving variations.";
        cvExperienceBullets.innerHTML = '<li>Work Experience sections parsed successfully. Ready for evaluation.</li>';
        return;
    }

    const sections = details.resume_sections;

    // Set initials & name
    cvName.textContent = filename.split('.')[0].replace(/_/g, ' ').replace(/-/g, ' ');
    cvInitials.textContent = cvName.textContent.charAt(0).toUpperCase();

    // 1. Find Summary / Profile Section
    const summarySec = sections.find(s => {
        const title = s.title.toLowerCase();
        return title.includes('summary') || title.includes('profile') || title.includes('about') || title.includes('objective');
    });

    if (summarySec && summarySec.content.length > 0) {
        cvSummary.textContent = summarySec.content.join(' ');
    } else {
        cvSummary.textContent = "Parsed professional profile. Core sections mapped and audited successfully.";
    }

    // 2. Find Experience / Work / Projects Section
    let expSec = sections.find(s => {
        const title = s.title.toLowerCase();
        return title.includes('experience') || title.includes('work') || title.includes('employment') || title.includes('history');
    });

    if (!expSec) {
        expSec = sections.find(s => s.title.toLowerCase().includes('projects'));
    }
    if (!expSec) {
        expSec = sections.find(s => s.title.toLowerCase().includes('skills'));
    }

    cvExperienceBullets.innerHTML = '';
    if (expSec && expSec.content.length > 0) {
        // Render up to first 4 parsed bullet points
        expSec.content.slice(0, 4).forEach(bullet => {
            const li = document.createElement('li');
            li.textContent = bullet;
            cvExperienceBullets.appendChild(li);
        });
    } else {
        // Fallback: list the sections we found
        const titlesList = sections.map(s => s.title).join(', ');
        const li = document.createElement('li');
        li.textContent = `Sections Extracted: ${titlesList}`;
        cvExperienceBullets.appendChild(li);
    }
}

function getKeywordClass(kw) {
    kw = kw.toLowerCase().trim();
    // Databases/SQL
    if (/sql|postgres|mysql|db|mongo|redis|query|database|nosql|factset|bloomberg|reuters/.test(kw)) {
        return 'tag-db';
    }
    // Languages
    if (/python|javascript|js|java|cpp|c\#|html|css|typescript|ts|ruby|php|golang|go|rust|english|multilingual/.test(kw)) {
        return 'tag-lang';
    }
    // Frameworks
    if (/fastapi|react|django|node|express|vue|angular|flask|bootstrap|tailwind|nextjs|spring/.test(kw)) {
        return 'tag-framework';
    }
    // Cloud/DevOps/Tools/Finance
    if (/aws|docker|kubernetes|k8s|gcp|azure|git|cicd|jenkins|cloud|linux|excel|valuation|modelling|cfa/.test(kw)) {
        return 'tag-cloud';
    }
    return '';
}

function renderActionItems(details) {
    if (!details) {
        actionItemsCard.style.display = 'none';
        return;
    }
    actionItemsCard.style.display = 'block';

    // Check for errors or empty results in details
    const tfidfDetails = details.tfidf_details || {};
    const embedDetails = details.embedding_details || {};
    const errMsg = details.error || tfidfDetails.error || embedDetails.error || (details.message ? details.message : null);

    if (errMsg) {
        missingKeywordsList.innerHTML = `<span style="background:none;border:none;color:var(--accent-rose);font-weight:700;font-size:0.85rem;">⚠️ Evaluation Error: ${errMsg}</span>`;
        semanticGapsList.innerHTML = `
            <div class="gap-item" style="background:#FFF5F5;border:1px solid #FEB2B2;border-radius:8px;padding:1rem;">
                <h6 style="color:#9B2C2C;font-size:0.85rem;font-weight:700;margin-bottom:0.25rem;">Analysis Could Not Be Completed</h6>
                <p style="color:#C53030;font-size:0.8rem;line-height:1.5;">
                    The scorer returned: "<em>${errMsg}</em>".<br><br>
                    <strong>Common Causes & Solutions:</strong><br>
                    • <strong>Empty/Stopword-only Job Description</strong>: Make sure the target job description contains actual tech requirements, role responsibilities, or technical terms.<br>
                    • <strong>Scanned Resume PDF</strong>: If your PDF is scanned or image-only, the text extractor will find no selectable text. Please upload a standard text-based PDF/DOCX resume.<br>
                    • <strong>Empty Document</strong>: Confirm that both the resume and the Job Description text fields have actual readable content.
                </p>
            </div>
        `;
        return;
    }

    // 1. Render Missing Keywords
    const missingKeywords = tfidfDetails.missing_keywords || [];
    
    missingKeywordsList.innerHTML = '';
    if (missingKeywords.length > 0) {
        // Take up to 12 keywords and color code
        missingKeywords.slice(0, 12).forEach(kw => {
            const span = document.createElement('span');
            span.textContent = kw;
            
            const categoryClass = getKeywordClass(kw);
            if (categoryClass) {
                span.classList.add(categoryClass);
            }
            
            missingKeywordsList.appendChild(span);
        });
    } else {
        missingKeywordsList.innerHTML = '<span style="background:none;border:none;color:var(--text-secondary);">No missing keywords detected!</span>';
    }

    // 2. Render Semantic Gaps (Similarity < 55%)
    const reqMatches = embedDetails.requirement_matches || [];
    
    semanticGapsList.innerHTML = '';
    const lowMatches = reqMatches.filter(match => match.similarity < 0.55);

    if (lowMatches.length > 0) {
        lowMatches.forEach(match => {
            const div = document.createElement('div');
            div.className = 'gap-item';
            
            // Build standard suggestion based on the requirement content
            let suggestion = "Add a bullet point under your experience detailing how you applied this concept or tool professionally.";
            const reqText = match.requirement.toLowerCase();
            
            if (reqText.includes('year') || reqText.includes('experience')) {
                suggestion = "Specify your years of hands-on experience or duration of related projects in your summary or education credentials.";
            } else if (reqText.includes('python') || reqText.includes('fastapi') || reqText.includes('backend')) {
                suggestion = "List backend frameworks (like FastAPI) in your skills and add a project description showing you built backend APIs.";
            } else if (reqText.includes('sql') || reqText.includes('database') || reqText.includes('postgres')) {
                suggestion = "Mention database design, query optimization, or database management in your project or experience details.";
            } else if (reqText.includes('excel') || reqText.includes('valuation') || reqText.includes('modelling')) {
                suggestion = "Clearly highlight financial modeling skills, DCF valuation, or advanced MS Excel project achievements in your CV.";
            } else if (reqText.includes('cfa') || reqText.includes('finance') || reqText.includes('bloomberg') || reqText.includes('factset') || reqText.includes('reuters')) {
                suggestion = "Describe experience or certifications in finance (e.g. CFA progress) and reference key terminals (Bloomberg, FactSet) used.";
            }

            div.innerHTML = `
                <h6>JD Requirement: "${match.requirement}"</h6>
                <p><strong>Recommendation:</strong> ${suggestion} <em>(Current match: ${Math.round(match.similarity * 100)}%)</em></p>
            `;
            semanticGapsList.appendChild(div);
        });
    } else {
        semanticGapsList.innerHTML = '<p style="font-size:0.85rem;color:var(--text-secondary);">Your resume has strong semantic coverage for all JD requirements!</p>';
    }
}

// Sign In / Create Account modal logic removed (auth now handles redirection to standalone /signin page)
